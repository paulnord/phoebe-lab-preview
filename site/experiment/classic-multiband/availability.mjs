// Exported from the same per-method decisions as the model manifest.
// An absent method or an unknown combination outside the original panel stays disabled.
const original = new Set(["Johnson:V", "Johnson:U", "Johnson:B", "SDSS:g", "SDSS:r", "Cousins:I", "GaiaDR3:BP", "GaiaDR3:RP", "TESS:T", "Johnson:J", "OGLE-IV:I", "GaiaDR3:G", "Kepler:mean"]);
const validated = {
  "Cousins:R": {
    "blackbody": [
      "corrected",
      "direct"
    ],
    "contact": [
      "direct"
    ],
    "detached": [
      "corrected",
      "direct"
    ],
    "semi_primary": [
      "direct"
    ],
    "semi_secondary": [
      "direct"
    ],
    "tmap_sdO": [
      "direct"
    ]
  },
  "SDSS:u": {
    "blackbody": [
      "direct"
    ],
    "contact": [
      "direct"
    ],
    "detached": [
      "corrected",
      "direct"
    ],
    "semi_primary": [
      "direct"
    ],
    "semi_secondary": [
      "direct"
    ],
    "tmap_sdO": [
      "direct"
    ]
  },
  "SDSS:i": {
    "blackbody": [
      "corrected",
      "direct"
    ],
    "contact": [
      "direct"
    ],
    "detached": [
      "corrected",
      "direct"
    ],
    "semi_primary": [
      "direct"
    ],
    "semi_secondary": [
      "direct"
    ],
    "tmap_sdO": [
      "direct"
    ]
  },
  "SDSS:z": {
    "blackbody": [
      "corrected",
      "direct"
    ],
    "contact": [
      "direct"
    ],
    "detached": [
      "corrected",
      "direct"
    ],
    "semi_primary": [
      "direct"
    ],
    "semi_secondary": [
      "direct"
    ],
    "tmap_sdO": [
      "direct"
    ]
  },
  "2MASS:J": {
    "blackbody": [
      "corrected",
      "direct"
    ],
    "contact": [
      "direct"
    ],
    "detached": [
      "corrected",
      "direct"
    ],
    "semi_primary": [
      "direct"
    ],
    "semi_secondary": [
      "direct"
    ],
    "tmap_sdO": [
      "direct"
    ]
  },
  "2MASS:H": {
    "blackbody": [
      "corrected",
      "direct"
    ],
    "contact": [
      "direct"
    ],
    "detached": [
      "corrected",
      "direct"
    ],
    "semi_primary": [
      "direct"
    ],
    "semi_secondary": [
      "direct"
    ],
    "tmap_sdO": [
      "direct"
    ]
  },
  "2MASS:Ks": {
    "blackbody": [
      "corrected",
      "direct"
    ],
    "contact": [
      "direct"
    ],
    "detached": [
      "corrected",
      "direct"
    ],
    "semi_primary": [
      "direct"
    ],
    "semi_secondary": [
      "direct"
    ],
    "tmap_sdO": [
      "direct"
    ]
  },
  "INTWFC:i": {
    "blackbody": [
      "corrected",
      "direct"
    ],
    "contact": [
      "direct"
    ],
    "detached": [
      "corrected",
      "direct"
    ],
    "semi_primary": [
      "direct"
    ],
    "semi_secondary": [
      "direct"
    ],
    "tmap_sdO": [
      "direct"
    ]
  }
};
export function methodsFor(band, group) {
  if (original.has(band)) return ['corrected', 'direct'];
  return validated[band]?.[group]?.slice() ?? [];
}
