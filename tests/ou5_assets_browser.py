"""Check on-demand passband selection, photometric comparisons and slider cost in Chromium."""
import os
import json
import sys
from playwright.sync_api import sync_playwright


def verify(url):
    with sync_playwright() as driver:
        browser = driver.chromium.launch(
            executable_path=os.environ.get("PHOEBE_CHROMIUM"),
            args=["--no-sandbox", "--disable-dev-shm-usage"],
        )
        page = browser.new_page()
        # Use a static resource on the same origin without queuing any native calculations.
        page.goto(url.rstrip("/") + "/examples/ou5-int-wfc-i.json")
        result = page.evaluate("""async () => {
          const {ou5Previews,compareOu5}=await import('/assets/ou5-preview.mjs');
          const {MODEL_BANDS,OU5_BANDS}=await import('/assets/passband.mjs');
          const bands=[...new Set([...MODEL_BANDS,...OU5_BANDS])];
          const files=()=>performance.getEntriesByType('resource').filter(
            e=>e.name.includes('/experiment/ou5/') && e.name.endsWith('.bin'));
          const examples=await Promise.all(OU5_BANDS.map(async b=>{
            const d=await (await fetch('/examples/ou5-int-wfc-'+b.at(-1)+'.json')).json();
            const p={...d.starting_parameters,omega:90};
            const phase=d.x.map(x=>{const u=(x-p.epoch)/p.period;return u-Math.round(u);});
            const flux=d.y.map(x=>Math.pow(10,-.4*x));
            return {d,p,obs:{phase,flux,magSigma:d.sigma,exposures:d.exposure_seconds}};
          }));
          const loaded=[];
          const source=ou5Previews(b=>loaded.push(b));
          if(files().length)throw Error('Unexpected eager fetch');
          const draws=[],first=[];
          let count=0;
          for(const band of bands){
            const a=performance.now();
            await source.prepare(band);
            first.push(performance.now()-a);
            if(loaded.at(-1)!==band)throw Error('Wrong asset selected');
            for(const {d,p,obs} of examples){
              const t=performance.now();
              for(let k=-30;k<=30;k++){
                if(Math.abs(k)>10 && k%2)continue;
                const inclination=82.1+k/10;
                const raw=source.curve(d,{...p,inclination,model_passband:band},band);
                if(raw?.passband!==band||raw.nearestSample)throw Error(band+' failed at '+inclination);
                const result=compareOu5(raw,obs,p.period);
                if(result?.comparison?.residual?.length!==d.x.length ||
                   !result.comparison.residual.every(Number.isFinite))throw Error('Exposure comparison');
                count++;
              }
              draws.push((performance.now()-t)/41);
              if (band===d.native_passband) {
                const before=performance.now();
                for (let k=0;k<100;k++) {
                  const edits={...p,inclination:77.1+k/10,primary_mass:.51,primary_teff:67500,
                    mass_ratio:.461,radius_secondary:.288,temperature_ratio:.0686,eccentricity:.001};
                  const raw=source.curve(d,edits,band);
                  if(!raw?.interpolated || !compareOu5(raw,obs,p.period)?.comparison.residual.every(Number.isFinite))
                    throw Error('Missing local preview for '+band);
                }
                draws.push((performance.now()-before)/100);
              }
            }
          }
          for(const band of bands)await source.prepare(band);
          if(files().length!==bands.length||loaded.length!==bands.length)throw Error('Repeated downloads');
          const q=(a,p)=>a.sort((x,y)=>x-y)[Math.round(p*(a.length-1))];
          return {count, model_files:files().length, bytes:files()[0].decodedBodySize,
            load_median_ms:q(first,.5), draw_median_ms:q(draws,.5), draw_p95_ms:q(draws,.95)};
        }""")
        assert result["count"] == 2829 and result["bytes"] == 251904
        print(json.dumps(result))
        browser.close()


if __name__ == "__main__":
    verify(sys.argv[1])
