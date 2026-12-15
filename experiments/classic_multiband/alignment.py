"""Check the raw/derived phase convention on a pinned training shard."""
import io
import subprocess
from common import *


def check():
    derived_path="derived/fft-targets/multiband-10k-20261211/cohorts/train/train-512-0000.npz"
    data=subprocess.check_output(["git","-C",CORPUS,"show",CORPUS_REV+":"+derived_path])
    raw=BATCH/"records/train/train-512-0000.npz"
    with np.load(raw,allow_pickle=False) as z, np.load(io.BytesIO(data),allow_pickle=False) as d:
        panel=z["passband"].tolist()
        assert panel==bands() and np.array_equal(z["phase"],GRID)
        assert np.array_equal(d["phase"],np.arange(512)/512)
        flux=z["flux_native_W_m2"]/z["normalization_native_W_m2"][:,:,None]
        idx={key:i for i,key in enumerate(d["curve_id"].tolist())}
        rows=np.array([[idx[c] for c in group] for group in z["curve_id"]])
        paired=d["flux"][rows]
        assert np.array_equal(d["passband"][rows],np.broadcast_to(panel,rows.shape))
        assert np.array_equal(np.roll(flux,-256,axis=-1).astype("float32"),paired)
        diff=flux-flux[:,:1]
        error=float(np.max(abs(np.roll(diff,-256,axis=-1)-(paired-paired[:,:1]))))
        assert error<3e-7
        dump(RESULTS/"phase-alignment.json",dict(training_systems=len(flux),bands=panel,
             raw_phase_start=-.5,derived_phase_start=0,raw_roll_in_training=0,
             derived_roll_in_training=0,training_reads_derived=False,
             phase_shift_for_crosscheck_only=256,all_float32_flux_samples_equal=True,
             max_paired_difference_discrepancy=error,raw_shard_sha256=digest(raw),
             derived_shard_sha256=hashlib.sha256(data).hexdigest()))


if __name__=="__main__":
    check()
