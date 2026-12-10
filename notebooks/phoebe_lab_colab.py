"""Run PHOEBE Lab Compute and Fit in this notebook's native Python PHOEBE runtime.

The browser renders the workbench controls, trained previews, and orbit playback.
Exact curves, bounded fits, residual statistics, exports, and native surface meshes
use the notebook's Python bridge and never fall back to browser WebAssembly.

The feature branch supplies the interface and geometry-specific models. Static support
files omitted from git may be proxied from the published site for display or download
compatibility; that asset proxy never handles scientific Compute or Fit requests.
"""
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from io import BytesIO
from pathlib import Path
import importlib.util
import hashlib
import json
import multiprocessing
import os
import queue
import sys
import threading
import tempfile
import traceback
import urllib.error
import urllib.parse
import urllib.request
import zipfile

SOURCE_REVISION = "3d65810361fdb7da818b40d59c72d14377d34991"
SOURCE_ARCHIVE = f"https://github.com/paulnord/phoebe-lab-preview/archive/{SOURCE_REVISION}.zip"
PUBLISHED_BASE = "https://paulnord.github.io/phoebe-lab-preview/"
_server = None
_thread = None
_download_root = None
_kernel = None
_ERROR_LIMIT = 900
_lazy_tables = None


def _bounded_native_error(error, limit=_ERROR_LIMIT):
    """Keep ordinary errors bounded while retaining decisive PHOEBE diagnostics."""
    text = str(error)
    if len(text) <= limit:
        return text
    marker = "Runtime diagnostic: "
    if marker not in text:
        return text[:limit]
    heading, detail = text.split(marker, 1)
    if len(heading) > 260:
        heading = heading[:257] + "..."
    fields = {}
    for field in detail.split("; "):
        key = field.split("=", 1)[0]
        fields[key] = field

    def compact_json(name):
        field = fields.get(name)
        if field is None:
            return None
        try:
            value = json.loads(field.split("=", 1)[1])
            if name == "diagnostic_probe" and isinstance(value, dict):
                failure = value.get("error")
                if isinstance(failure, str) and len(failure) > 120:
                    value["error"] = failure[:117] + "..."
            return name + "=" + json.dumps(value, sort_keys=True, separators=(",", ":"))
        except (ValueError, TypeError):
            return field

    # These are the discriminators needed when the authoritative atmosphere
    # result is NaN.  Put them before provenance and the long physical payload.
    ordered = [
        compact_json("diagnostic_probe"), compact_json("compute_options"),
        fields.get("samples"), fields.get("invalid"), fields.get("invalid phases"),
        fields.get("finite range"), fields.get("quality"), fields.get("libphoebe"),
        fields.get("ceclipse"), fields.get("platform"), fields.get("libc"),
    ]
    result = heading + marker
    for field in (field for field in ordered if field):
        candidate = result + ("; " if not result.endswith(marker) else "") + field
        if len(candidate) <= limit:
            result = candidate
    return result[:limit]


def print_last_native_diagnostic():
    """Print the current kernel's last full invalid-curve diagnostic, if any."""
    if _kernel is None:
        value = "PHOEBE Lab native kernel is not running."
    else:
        getter = getattr(_kernel.model, "last_invalid_curve_diagnostic", None)
        value = getter() if getter is not None else "This engine does not expose a saved diagnostic."
    print(value)
    return value


def _cgroup_cpu_quota():
    """Return the cgroup CPU quota as CPU equivalents, when one is configured."""
    try:
        v2=Path("/sys/fs/cgroup/cpu.max")
        if v2.is_file():
            quota,period=v2.read_text().split()[:2]
            if quota!="max" and float(period)>0:return float(quota)/float(period)
        quota_path=Path("/sys/fs/cgroup/cpu/cpu.cfs_quota_us")
        period_path=Path("/sys/fs/cgroup/cpu/cpu.cfs_period_us")
        if quota_path.is_file() and period_path.is_file():
            quota=float(quota_path.read_text());period=float(period_path.read_text())
            if quota>0 and period>0:return quota/period
    except (OSError,ValueError,IndexError):
        pass
    return None


def detected_cpu_capacity():
    """Report scheduling capacity separately from native-engine worker support."""
    affinity=len(os.sched_getaffinity(0)) if hasattr(os,"sched_getaffinity") else int(os.cpu_count() or 1)
    quota=_cgroup_cpu_quota()
    usable=min(float(affinity),quota) if quota is not None else float(affinity)
    return {"affinity_cpus":affinity,"cgroup_quota_cpus":None if quota is None else round(quota,3),
            "usable_cpu_equivalents":round(max(0.001,usable),3)}


def supported_native_workers(capacity=None):
    """Return the truthful phase-worker limit for this Python runtime."""
    capacity=capacity or detected_cpu_capacity()
    if "fork" not in multiprocessing.get_all_start_methods():return 1
    return max(1,min(4,int(capacity["usable_cpu_equivalents"])))


def _load_native_planck(model_path, module_name):
    """Load and install the reviewed native-only passband integration."""
    path=Path(model_path).with_name("native_planck.py")
    spec=importlib.util.spec_from_file_location(module_name,path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    module.install_low_temperature_planck()
    return module


def _phase_worker_loop(model_path,tasks,results,slot):
    """Keep one independent native PHOEBE model warm for exact phase batches."""
    try:
        os.environ.update(PHOEBE_ENABLE_ONLINE_PASSBANDS="FALSE",PHOEBE_ENABLE_MPI="FALSE",
                          PHOEBE_MULTIPROC_NPROCS="0",OMP_NUM_THREADS="1",OPENBLAS_NUM_THREADS="1")
        native_planck=_load_native_planck(model_path,f"phoebe_lab_native_planck_worker_{slot}")
        native_planck.reset_inherited_roundoff_filters()
        spec=importlib.util.spec_from_file_location(f"phoebe_lab_phase_worker_{slot}",model_path)
        model=importlib.util.module_from_spec(spec);spec.loader.exec_module(model)
        results.put(("ready",slot,os.getpid()))
        while True:
            task=tasks.get()
            if task is None:return
            task_id,payload=task
            try:
                before=native_planck.activation_count()
                with native_planck.capture_critical_volume_roundoff() as roundoff:
                    value=model.worker_flux(payload)
                results.put(("result",task_id,value,roundoff.count,
                             native_planck.activation_count()-before))
            except BaseException as error:
                results.put(("error",task_id,f"{type(error).__name__}: {error}",traceback.format_exc()))
    except BaseException as error:
        results.put(("startup_error",slot,f"{type(error).__name__}: {error}",traceback.format_exc()))


class NativePhaseWorkers:
    """Persistent forked PHOEBE helpers; the notebook process remains worker one."""
    def __init__(self,model_path):
        self.model_path=str(model_path);self.context=multiprocessing.get_context("fork")
        self.tasks=None;self.results=None;self.processes=[];self.pids=[];self.sequence=0

    def _start(self,count):
        self.close();self.tasks=self.context.Queue();self.results=self.context.Queue();self.pids=[]
        self.processes=[self.context.Process(target=_phase_worker_loop,
                           args=(self.model_path,self.tasks,self.results,slot),daemon=True)
                        for slot in range(count)]
        for process in self.processes:process.start()

    def close(self):
        for process in self.processes:
            if process.is_alive():process.terminate()
        for process in self.processes:process.join(timeout=2)
        for channel in (self.tasks,self.results):
            if channel is not None:
                try:channel.close()
                except Exception:pass
        self.tasks=None;self.results=None;self.processes=[];self.pids=[]

    def calculate(self,payloads,local_flux,cancelled):
        """Compute one wave, preserving generator order and stopping stale helpers."""
        helper_count=max(0,len(payloads)-1)
        if helper_count<1:return [local_flux(payloads[0])],0,0
        if len(self.processes)<helper_count:self._start(helper_count)
        task_ids=[]
        for payload in payloads[1:]:
            self.sequence+=1;task_ids.append(self.sequence);self.tasks.put((self.sequence,payload))
        local=local_flux(payloads[0])
        if cancelled.is_set():self.close();raise RuntimeError("Cancelled.")
        pending=set(task_ids);answers={};roundoff_count=0;planck_activations=0
        while pending:
            if cancelled.is_set():self.close();raise RuntimeError("Cancelled.")
            if any(not process.is_alive() for process in self.processes):
                self.close();raise RuntimeError("A native PHOEBE phase worker stopped unexpectedly.")
            try:message=self.results.get(timeout=.05)
            except queue.Empty:continue
            kind=message[0]
            if kind=="ready":
                self.pids.append(message[2]);continue
            if kind in ("startup_error","error"):
                self.close();raise RuntimeError(f"Native PHOEBE phase worker failed: {message[2]}")
            _,task_id,value,warnings,activations=message
            if task_id in pending:
                answers[task_id]=value;pending.remove(task_id)
                roundoff_count+=warnings;planck_activations+=activations
        return [local]+[answers[task_id] for task_id in task_ids],roundoff_count,planck_activations


# The official compact files below were checked HDU by HDU against the full
# training pair for CK2004/blackbody. Unknown revisions do not inherit previews.
_COMPACT_CALIBRATION = {
    "Bolometric:900-40000": (
        "cd13ca245ef87cc7c09209fac2a7faf93e544084f4c1575dc486b9b48d01bd5f",
        "f26d83cffda340f3f3daeb482c0689cb4380b19abd94ac58bfda1ab1134e906e",
    ),
    "Johnson:V": (
        "230fa3a6bc0f42e5109b32f3391263c123e9567529f2170edf31d96e2caa6211",
        "90df54d131cd770628a6d06d7ec9c2c9206bd2b41449820f0d713610bdf0f469",
    ),
}
_TABLE_FILES = {"Bolometric:900-40000": "bolometric.fits", "Johnson:V": "johnson_v.fits"}


class LazyAtmosphereTables:
    """Manage two version-pinned PHOEBE 2.5.4 table registries in one kernel."""

    def __init__(self, passbands, root, opener=None):
        self.passbands = passbands
        self.root = Path(root)
        self.opener = opener or urllib.request.urlopen
        self.registries = {}
        self.metadata = {}

    def _prepare(self, profile, cancelled):
        from astropy.io import fits

        content = "all" if profile == "tmap" else "ck2004,blackbody"
        wanted = {"ck2004:Inorm", "ck2004:Imu", "ck2004:ld",
                  "ck2004:ldint", "blackbody:Inorm"}
        if profile == "tmap":
            wanted |= {"tmap_sdO:Inorm", "tmap_sdO:Imu", "tmap_sdO:ld", "tmap_sdO:ldint"}
        directory = self.root / profile
        directory.mkdir(parents=True, exist_ok=True)
        prior = {name: self.passbands._pbtable.get(name) for name in _TABLE_FILES}
        entries, metadata = {}, {}
        try:
            for name, filename in _TABLE_FILES.items():
                path = directory / filename
                part = path.with_suffix(".part")
                if not path.is_file():
                    url = f"https://tables.phoebe-project.org/pbs/{name}/{content}?phoebe_version=2.5.4&gzipped=False"
                    try:
                        digest = hashlib.sha256()
                        with self.opener(url, timeout=120) as source, part.open("wb") as target:
                            while True:
                                if cancelled is not None and cancelled.is_set():
                                    raise RuntimeError("Cancelled.")
                                chunk = source.read(1024 * 1024)
                                if not chunk:
                                    break
                                digest.update(chunk)
                                target.write(chunk)
                        with fits.open(part) as hdus:
                            last = hdus[-1].fileinfo()
                            if last["datLoc"] + last["datSpan"] != part.stat().st_size:
                                raise ValueError("Incomplete passband FITS file.")
                            header = hdus[0].header
                            if f"{header['PBSET']}:{header['PBNAME']}" != name:
                                raise ValueError("Passband identifier does not match.")
                        part.replace(path)
                    finally:
                        part.unlink(missing_ok=True)
                else:
                    with path.open("rb") as source:
                        digest = hashlib.file_digest(source, "sha256")
                # Version-pinned PHOEBE registry API. Do not install to, or
                # change, the user's persistent PHOEBE folder.
                self.passbands._init_passband(str(path))
                entry = self.passbands._pbtable.get(name)
                if not entry or Path(entry["fname"]) != path or not wanted.issubset(entry["content"]):
                    path.unlink(missing_ok=True)
                    raise ValueError(f"{name} is missing required {profile} table content.")
                if profile == "ordinary" and any(key.startswith("tmap_") for key in entry["content"]):
                    path.unlink(missing_ok=True)
                    raise ValueError(f"{name} returned full tables instead of ordinary-only data.")
                entries[name] = entry
                metadata[name] = {"timestamp": str(entry["timestamp"]), "sha256": digest.hexdigest(),
                                  "bytes": path.stat().st_size}
        finally:
            for name, entry in prior.items():
                if entry is None:
                    self.passbands._pbtable.pop(name, None)
                else:
                    self.passbands._pbtable[name] = entry
        self.registries[profile] = entries
        self.metadata[profile] = metadata

    def ensure(self, profile, cancelled=None):
        if profile in self.registries:
            return
        try:
            self._prepare(profile, cancelled)
        except Exception as error:
            if cancelled is not None and cancelled.is_set():
                raise RuntimeError("Cancelled.") from error
            tables = "TMAP" if profile == "tmap" else "ordinary"
            raise RuntimeError(f"Could not load the {tables} atmosphere tables. Retry the calculation. {error}") from error

    def activate(self, profile):
        self.passbands._pbtable.update(self.registries[profile])

    def browser_metadata(self):
        ordinary = self.metadata.get("ordinary", {})
        blackbody_hashes = {
            name: full for name, (compact, full) in _COMPACT_CALIBRATION.items()
            if ordinary.get(name, {}).get("sha256") == compact
        }
        return {"passbands": self.metadata.get("tmap", {}),
                "blackbody_table_sha256": blackbody_hashes}


class NativeKernel:
    """Serialize the shared UI's heavy work through native PHOEBE in Python."""
    def __init__(self, site, lazy_hot_passbands=False):
        global _lazy_tables
        os.environ.update(PHOEBE_ENABLE_ONLINE_PASSBANDS="FALSE", PHOEBE_ENABLE_MPI="FALSE",
                          PHOEBE_MULTIPROC_NPROCS="0", OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1")
        path = Path(site) / "engine" / "model.py"
        self.tables = None
        if lazy_hot_passbands:
            from phoebe.atmospheres import passbands
            if _lazy_tables is None:
                _lazy_tables = LazyAtmosphereTables(passbands, tempfile.mkdtemp(prefix="phoebe-lab-tables-"))
            self.tables = _lazy_tables
            if "ordinary" not in self.tables.registries:
                print("Loading ordinary PHOEBE passbands (no TMAP download)…", flush=True)
            self.tables.ensure("ordinary")
            self.tables.activate("ordinary")
        self.native_planck=_load_native_planck(path,"phoebe_lab_native_planck")
        spec = importlib.util.spec_from_file_location("phoebe_lab_native_model", path)
        self.model = importlib.util.module_from_spec(spec); spec.loader.exec_module(self.model)
        self.model_path=path;self.capacity=detected_cpu_capacity()
        self.supported_workers=supported_native_workers(self.capacity)
        self.phase_workers=NativePhaseWorkers(path)
        self.lock = threading.Lock(); self.jobs = {}; self.jobs_lock = threading.Lock()
        self.ordinary_environment = self.model.runtime_diagnostic() if self.tables is not None else None

    def passband_metadata(self):
        if getattr(self, "tables", None) is not None:
            return self.tables.browser_metadata()
        return {"passbands": json.loads(os.environ.get("PHOEBE_HOT_PASSBAND_METADATA", "{}"))}

    def _needs_tmap(self, operation, payload):
        if getattr(self, "tables", None) is None or operation != "compute":
            return False
        params = payload.get("parameters", {})
        if params.get("hot_atmosphere") != "tmap_sdO":
            return False
        # Validate before requesting any hot files, especially observations-only examples.
        self.model._check_native_passband(payload.get("dataset", {}), self.model.parameters(params))
        return True

    @contextmanager
    def _active_tables(self, tmap, cancelled):
        if not tmap:
            yield
            return
        self.tables.ensure("tmap", cancelled)
        self.tables.activate("tmap")
        self.model.runtime_diagnostic.cache_clear()
        try:
            yield
        finally:
            self.tables.activate("ordinary")
            self.model.runtime_diagnostic.cache_clear()

    def close(self):self.phase_workers.close()

    def _worker_count(self,payload):
        value=payload.get("workers",1)
        if type(value) is not int or not 1<=value<=self.supported_workers:
            raise ValueError(f"Choose between 1 and {self.supported_workers} native phase workers.")
        return value

    def status(self):
        return {"backend":"native-python", "version":self.model.phoebe.__version__,
                "runtime":f"{sys.executable} · Python {sys.version.split()[0]}", "pid":os.getpid(),
                "environment":getattr(self,"ordinary_environment",None) or self.model.runtime_diagnostic(),
                "cpu_capacity":self.capacity,"supported_workers":self.supported_workers,
                "recommended_workers":self.supported_workers,
                "worker_backend":"persistent-python-processes",
                "low_temperature_planck":"native-colab-validated",
                "worker_pids":[process.pid for process in self.phase_workers.processes if process.is_alive()]}

    def cancel(self, job_id):
        with self.jobs_lock:
            event = self.jobs.get(str(job_id))
        if event is not None: event.set()

    def stream(self, job_id, operation, payload):
        """Yield native progressive updates for the Colab iframe transport."""
        job_id=str(job_id);cancelled=threading.Event()
        with self.jobs_lock:self.jobs[job_id]=cancelled
        try:
            with self.lock:
                tmap = self._needs_tmap(operation, payload)
                if tmap and "tmap" not in self.tables.registries:
                    yield {"type":"progress", "stage":"Downloading TMAP atmosphere tables (first use in this runtime)…"}
                with self._active_tables(tmap, cancelled), self.native_planck.capture_critical_volume_roundoff() as roundoff:
                    if tmap:
                        yield {"type":"progress", "stage":"TMAP tables ready · calculating native PHOEBE curve…",
                               **self.passband_metadata()}
                    if operation not in ("compute","fit"):raise ValueError("Unknown streamed native operation.")
                    workers=self._worker_count(payload);worker_warnings=0;worker_activations=0
                    activation_start=self.native_planck.activation_count()
                    steps=(self.model.progressive_fit if operation=="fit" else self.model.progressive_curve)(dict(payload,workers=workers))
                    response=None
                    while True:
                        if cancelled.is_set():raise RuntimeError("Cancelled.")
                        try:update=next(steps) if response is None else steps.send(response)
                        except StopIteration:return
                        response=None
                        if update["type"]=="work":
                            payloads=[{"parameters":update["parameters"],"quality":update["quality"],"indices":indices}
                                      for indices in update["groups"]]
                            response,warnings,activations=self.phase_workers.calculate(
                                payloads,self.model.worker_flux,cancelled)
                            worker_warnings+=warnings;worker_activations+=activations
                            continue
                        if update["type"]=="result":
                            update["result"]["runtime"]="Colab native Python"
                            update["result"]["native_python"]=True
                            parameters=update["result"].get("parameters",{})
                            surface=any(parameters.get(key) for key in ("contact","semidetached","distortion","irradiation"))
                            update["result"]["surface_workers"]=workers if surface and not parameters.get("hot_atmosphere") else 1
                            warning_count=roundoff.count+worker_warnings
                            activation_count=(self.native_planck.activation_count()-activation_start+
                                              worker_activations)
                            update["result"]["native_planck_activations"]=activation_count
                            if warning_count:
                                summary=self.native_planck.warning_summary(warning_count)
                                update["result"]["native_warning_summary"]=summary
                                print("PHOEBE Lab:",summary["message"],flush=True)
                        yield update
        finally:
            with self.jobs_lock:self.jobs.pop(job_id,None)

    def run(self, job_id, operation, payload):
        job_id=str(job_id);cancelled=threading.Event()
        with self.jobs_lock:self.jobs[job_id]=cancelled
        try:
            with self.lock:
                tmap = self._needs_tmap(operation, payload)
                with self._active_tables(tmap, cancelled), self.native_planck.capture_critical_volume_roundoff() as roundoff:
                    if cancelled.is_set(): raise RuntimeError("Cancelled.")
                    activation_start=self.native_planck.activation_count()
                    if operation == "surface":
                        value=self.model.surface_mesh(payload)
                        answer={"value":value,"runtime":self.status()}
                    else:
                        if operation == "fit":
                            result=self.model.fit(dict(payload,workers=self._worker_count(payload)))
                        elif operation == "compute":
                            result=None
                            for update in self.model.progressive_curve(dict(payload,workers=self._worker_count(payload))):
                                if cancelled.is_set(): raise RuntimeError("Cancelled.")
                                if update["type"]=="work":raise RuntimeError("Non-streaming parallel compute is unavailable.")
                                if update["type"] == "result":result=update["result"]
                            if result is None:raise RuntimeError("Native PHOEBE did not return a complete curve.")
                        else:raise ValueError("Unknown native operation.")
                        result["runtime"]="Colab native Python";result["native_python"]=True
                        result["native_planck_activations"]=(
                            self.native_planck.activation_count()-activation_start)
                        answer={"result":result,"runtime":self.status()}
                    if roundoff.count:
                        summary=self.native_planck.warning_summary(roundoff.count)
                        answer["native_warning_summary"]=summary
                        print("PHOEBE Lab:",summary["message"],flush=True)
                    return answer
        finally:
            with self.jobs_lock:self.jobs.pop(job_id,None)


def find_local_site(start=None):
    """Return a checkout's site directory when the notebook runs locally."""
    here = Path(start or Path.cwd()).resolve()
    for candidate in (here, *here.parents):
        site = candidate / "site"
        if (site / "index.html").is_file() and (site / "assets" / "app.js").is_file():
            return site
    return None


def download_feature_site(url=SOURCE_ARCHIVE):
    """Download the feature-branch site when no local checkout is available."""
    global _download_root
    request = urllib.request.Request(url, headers={"User-Agent": "PHOEBE-Lab-Colab"})
    with urllib.request.urlopen(request, timeout=120) as response:
        archive = response.read()
    root = Path(tempfile.mkdtemp(prefix="phoebe-lab-colab-"))
    with zipfile.ZipFile(BytesIO(archive)) as bundle:
        bundle.extractall(root)
    matches = list(root.glob("*/site/index.html"))
    if len(matches) != 1:
        raise RuntimeError("The PHOEBE Lab source archive did not contain one site directory.")
    _download_root = root
    return matches[0].parent


class LabOverlayHandler(SimpleHTTPRequestHandler):
    """Serve the branch UI and native bridge, proxying only omitted static assets."""
    published_base = PUBLISHED_BASE
    native_kernel = None

    def log_message(self, format, *args):
        pass

    def _local_path(self):
        relative = urllib.parse.unquote(urllib.parse.urlsplit(self.path).path).lstrip("/")
        candidate = (Path(self.directory) / relative).resolve()
        root = Path(self.directory).resolve()
        return candidate if candidate == root or root in candidate.parents else None

    def _proxy(self, head=False):
        path = urllib.parse.urlsplit(self.path)
        remote = urllib.parse.urljoin(self.published_base, path.path.lstrip("/"))
        if path.query:
            remote += "?" + path.query
        headers = {"User-Agent": "PHOEBE-Lab-Colab"}
        if self.headers.get("Range"):
            headers["Range"] = self.headers["Range"]
        try:
            with urllib.request.urlopen(urllib.request.Request(remote, headers=headers), timeout=120) as response:
                self.send_response(response.status)
                for name in ("Content-Type", "Content-Length", "Content-Range", "Accept-Ranges", "Cache-Control", "ETag"):
                    if response.headers.get(name):
                        self.send_header(name, response.headers[name])
                self.end_headers()
                if not head:
                    while chunk := response.read(1024 * 256):
                        self.wfile.write(chunk)
        except urllib.error.HTTPError as error:
            self.send_error(error.code, f"Published runtime asset unavailable: {path.path}")
        except Exception as error:
            self.send_error(502, f"Could not load published runtime asset: {error}")

    def _json(self, value, status=200):
        data=json.dumps(value,allow_nan=False).encode()
        self.send_response(status);self.send_header("Content-Type","application/json")
        self.send_header("Content-Length",str(len(data)));self.send_header("Cache-Control","no-store")
        self.end_headers();self.wfile.write(data)

    def _stream(self, job_id, operation, payload):
        self.send_response(200);self.send_header("Content-Type","application/x-ndjson; charset=utf-8")
        self.send_header("Cache-Control","no-store");self.send_header("X-Content-Type-Options","nosniff")
        self.end_headers()
        try:
            for update in self.native_kernel.stream(job_id,operation,payload):
                self.wfile.write(json.dumps(update,allow_nan=False).encode()+b"\n");self.wfile.flush()
        except (BrokenPipeError,ConnectionResetError):return
        except Exception as error:
            try:self.wfile.write(json.dumps({"type":"error","error":_bounded_native_error(error)}).encode()+b"\n");self.wfile.flush()
            except (BrokenPipeError,ConnectionResetError):return

    def _serve_colab_index(self):
        text=(Path(self.directory)/"index.html").read_text()
        metadata=getattr(self.native_kernel,"passband_metadata", lambda:{"passbands":json.loads(os.environ.get("PHOEBE_HOT_PASSBAND_METADATA","{}"))})()
        metadata["table_sha256"]={name:pb["sha256"] for name,pb in metadata["passbands"].items()}
        manifest=json.dumps(metadata,ensure_ascii=True).replace("<","\\u003c")
        config='<meta name="phoebe-compute-backend" content="colab-native-required"><script>globalThis.PHOEBE_COLAB_NATIVE_REQUIRED=true;globalThis.PHOEBE_COLAB_NATIVE={endpoint:new URL("./_phoebe_native/",location.href).href,...'+manifest+'};</script>'
        data=text.replace("</head>",config+"\n</head>").encode()
        self.send_response(200);self.send_header("Content-Type","text/html; charset=utf-8")
        self.send_header("Content-Length",str(len(data)));self.send_header("Cache-Control","no-store")
        self.end_headers();self.wfile.write(data)

    def do_GET(self):
        path=urllib.parse.urlsplit(self.path).path
        if path == "/_phoebe_native/status" and self.native_kernel:return self._json(self.native_kernel.status())
        if path in ("/","/index.html") and self.native_kernel:return self._serve_colab_index()
        local = self._local_path()
        if local is not None and local.exists():
            return super().do_GET()
        return self._proxy(False)

    def do_POST(self):
        path=urllib.parse.urlsplit(self.path).path
        if not self.native_kernel or path not in ("/_phoebe_native/run","/_phoebe_native/stream","/_phoebe_native/cancel"):
            return self._json({"error":"Native Colab backend is unavailable."},404)
        try:
            length=int(self.headers.get("Content-Length","0"))
            if length<2 or length>10_000_000:raise ValueError("Invalid request size.")
            message=json.loads(self.rfile.read(length))
            if path.endswith("/cancel"):
                self.native_kernel.cancel(message.get("id"));return self._json({"cancelled":True})
            if path.endswith("/stream"):
                return self._stream(message.get("id"),message.get("operation"),message.get("payload",{}))
            value=self.native_kernel.run(message.get("id"),message.get("operation"),message.get("payload",{}))
            try:return self._json(value)
            except (BrokenPipeError,ConnectionResetError):return
        except Exception as error:
            try:return self._json({"error":_bounded_native_error(error)},409 if "Cancelled" in str(error) else 400)
            except (BrokenPipeError,ConnectionResetError):return

    def do_HEAD(self):
        local = self._local_path()
        if local is not None and local.exists():
            return super().do_HEAD()
        return self._proxy(True)


def start_lab(site=None, kernel=None, *, lazy_hot_passbands=False):
    """Start or restart the loopback server and return it."""
    global _server, _thread, _kernel
    if _server is not None:
        _server.shutdown()
        _server.server_close()
        if hasattr(_kernel,"close"):_kernel.close()
    site = Path(site) if site is not None else find_local_site()
    if site is None:
        site = download_feature_site()
    if kernel is None:kernel=NativeKernel(site, lazy_hot_passbands=lazy_hot_passbands)
    _kernel=kernel
    handler_class=type("BoundLabOverlayHandler",(LabOverlayHandler,),{"native_kernel":kernel})
    handler = partial(handler_class, directory=str(site.resolve()))
    _server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    _thread = threading.Thread(target=_server.serve_forever, name="phoebe-lab", daemon=True)
    _thread.start()
    return _server


def show_lab(height=1050, site=None, *, lazy_hot_passbands=False):
    """Display the PHOEBE Lab workbench served by this notebook kernel."""
    server = start_lab(site, lazy_hot_passbands=True) if lazy_hot_passbands else start_lab(site)
    port = server.server_address[1]
    try:
        from google.colab import output
    except ImportError:
        from IPython.display import IFrame, display
        display(IFrame(src=f"http://127.0.0.1:{port}/", width="100%", height=height))
    else:
        output.serve_kernel_port_as_iframe(port, height=height)
    return server


def stop_lab():
    global _server, _kernel
    if _server is not None:
        _server.shutdown()
        _server.server_close()
        _server = None
    if hasattr(_kernel,"close"):_kernel.close()
    _kernel=None
