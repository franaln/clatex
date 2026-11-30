title: Photon ID Combination\\update
meeting: Photon ID meeting

# Photon ID Combination

::: 0.65
- Run-2 data, release 22
- Package here with instructions: [PhotonEfficiencyCombination](https://gitlab.cern.ch/ATLAS-EGamma/Software/PhotonID/PhotonEfficiencyCombination)
- Binning:
  - Converted, unconverted
  - $|\eta| = [0,0.6], [0.6,0.8], [0.8,1.37], [1.52,1.81], [1.81,2.01], [2.01,2.37]$
  - $\pt = [7, 10, 15, 20, 25, 30, 35, 40, 45, 50, 60, 80, 100, 125, 150, 175, 250, 350, 1500]$ GeV
- Methods:
  - Matrix method (50-1500 \gev)
  - Electron extrapolation (25-250 \gev)
  - Radiative Z (7-100 \gev)
- Combination assuming no correlation between regions taking weighted average between measurements (BLUE)
::: 0.35
| Systematic | MM | EE | RZ | scale=0.6
|---|---|---|---|
| Closure | x | x | x |
| (RZ) Bkg estimation | | | x |
| (RZ) Bkg estimation diff | | | x |
| (RZ) fit range | | | x |
| (MM) MC stat | x | | |
| (MM) Track iso | x | | |
| (MM) FF variation | x | | |
:::

! eff_measurement_range w=0.7 h=0.3

# Comparison using or not the MM low \pt bins

! plots_22jan/fig_photonID_efficiency_SF_vs_pt__c_etabin0.pdf plots_22jan_mmpt50/fig_photonID_efficiency_SF_vs_pt__c_etabin0.pdf

- The following results/plots are using MM only from $\pt > 50$ GeV
- Plots using the full MM results and detailed comparison in the backup slides

# Efficiencies and SFs. Converted
! plots_22jan_mmpt50/fig_photonID_efficiency_SF_vs_pt__c_etabin*.pdf

# Efficiencies and SFs. Unconverted
! plots_22jan_mmpt50/fig_photonID_efficiency_SF_vs_pt__u_etabin*.pdf

# Scale Factors and uncertainties. Converted
! plots_22jan_mmpt50/fig_photonID_SF_2D__c.pdf plots_22jan_mmpt50/fig_photonID_SF_unc_2D__c.pdf

# Comparison with R21. Converted
! plots_22jan_mmpt50_cmp_r21/cmp_sf_vs_pt__c_etabin[1245].pdf
! plots_22jan_mmpt50_cmp_r21/cmp_unc_vs_pt__c_etabin[1245].pdf

# Test inline stuff
- Tight_VarRad ID, 16% of objects, `Eadded_Lr2 != 0`, **bold** and ==highlight==
- Arrow -> and implies =>, link https://indico.cern.ch/event/1677573/
1. Numbered
2. Second
   - nested bullet

$$ \epsilon = \frac{N_{pass}}{N_{total}} $$

```
egmce_ntuple -w grid -c config_ntuple.json
```

@backup

#! Results using the full pt range for MM

# Efficiencies and SFs. Converted (full MM)
! plots_22jan/fig_photonID_efficiency_SF_vs_pt__c_etabin*.pdf
