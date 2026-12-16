// One entry per cached predictor (or Ou 5 sample set). The loader still owns
// decoding and verification. Finishing the transfer alone never signals Ready.
export function previewDownload(load, progress, retry=false) {
  const files = [];
  const entry = {
    loaded: 0,
    get total() {
      return files.every(n => n > 0) ? files.reduce((a,b) => a+b, 0) : 0;
    }
  };
  async function fetchModel(url) {
    const index = files.push(0) - 1;
    const response = await fetch(url, retry ? {cache:'reload'} : undefined);
    if (!response.ok || !response.body || !progress) return response;
    // Fetch exposes decoded bytes. Content-Length may describe the encoded body.
    const encoding = response.headers.get('Content-Encoding');
    if (!encoding || encoding === 'identity') files[index] = Number(response.headers.get('Content-Length')) || 0;
    progress();
    const stream = response.body.pipeThrough(new TransformStream({
      transform(chunk, controller) {
        entry.loaded += chunk.byteLength;
        controller.enqueue(chunk);
        progress();
      }
    }));
    return new Response(stream, response);
  }
  entry.promise = load(fetchModel).then(value => {
    entry.value = value;
  }, error => {
    entry.failed = true;
    console.warn('Preview download or verification failed', error);
  });
  return entry;
}

function byteCount(bytes) {
  return bytes < 1e6 ? Math.round(bytes/1000)+' kB' : (bytes/1e6).toFixed(1)+' MB';
}

// Read the current selection on each paint. An older request can finish in the
// background without taking over the indicator or making Retry target that file.
export function previewIndicator(row, selection) {
  const label = row.querySelector('[role=status]');
  const size = row.querySelector('.preview-size');
  const bar = row.querySelector('progress');
  const retry = row.querySelector('button');
  let active = [], transfers = [], frame;
  function paint() {
    frame = null;
    const current = selection();
    row.hidden = !current;
    if (!current) return;
    const {band, reason} = current;
    const failed = active.some(entry => entry.failed);
    const pending = active.some(entry => !entry.value);
    const loaded = transfers.reduce((sum, entry) => sum + entry.loaded, 0);
    const total = transfers.every(entry => entry.total)
      ? transfers.reduce((sum, entry) => sum + entry.total, 0) : 0;
    let state, message;
    if (failed) {
      state = 'failed';
      message = 'Download failed · '+band;
    } else if (pending) {
      state = 'loading';
      message = (total && loaded === total ? 'Checking' : 'Downloading')+' · '+band;
    } else if (!active.length || reason) {
      state = 'native';
      message = reason || 'Native PHOEBE only · '+band;
    } else {
      state = 'ready';
      message = 'Ready · '+band+(transfers.length ? '' : ' · cached');
    }
    if (row.dataset.state !== state) row.dataset.state = state;
    if (label.textContent !== message) label.textContent = message;
    retry.hidden = state !== 'failed';
    bar.hidden = size.hidden = state !== 'loading';
    if (bar.hidden) return;
    const known = total && loaded <= total;
    size.textContent = known ? byteCount(loaded)+' of '+byteCount(total) : loaded ? byteCount(loaded) : '';
    if (known) {
      bar.max = total;
      bar.value = loaded;
    } else bar.removeAttribute('value');
  }
  function update() {
    frame ??= requestAnimationFrame(paint);
  }
  function select(entries) {
    if (entries.length !== active.length || entries.some((entry, i) => entry !== active[i])) {
      active = entries;
      transfers = entries.filter(entry => !entry.value);
    }
    update();
  }
  return {select, update, includes: entry => active.includes(entry)};
}
