# LowCostRheoKit
---

LCRK is an open-source, 3D-printed vane rheometer designed for measuring shear stress, torque response, and flow behaviour in non-Newtonian fluids such as clay slurries, cornstarch mixtures, sand–water suspensions, and debris-flow analogues. It is built around widely available components (Arduino, HX711, NEMA17, OLED display) and fully compatible with low-cost FDM printers such as the Bambu Lab A1 Mini. All hardware designs, firmware, calibration tools, and documentation are included in this repository.

<p align="center">
  <img src="docs/LCRK.png" alt="LCRK Logo" width="350">
</p>

## Design Origin, Inspiration, and Rebuild Notes

This design was **inspired by**, but **fully rebuilt and redesigned from scratch**, 
drawing conceptual influence from the following publication:

**Knutson, M.; Weerakoon, S. P.; Ticknor, C. J.; Yavitt, B. M.; Priye, A. (2025)**  
*Development and Implementation of a Low-Cost 3D-Printed Rotational Viscometer for Rheology and Fluid Mechanics Education.*  
**Journal of Chemical Education**, 102(3), 1138–1145.  
https://doi.org/10.1021/acs.jchemed.4c01490

The present instrument **does not reuse**, copy, or modify their STL or 
CAD files. The entire geometry, assembly, housing, load-cell integration, 
and stepper-driven architecture were **designed from scratch** to support 
a true **four-blade vane geometry** suited for non-Newtonian, 
sediment–water mixtures.

The torque-to-shear-stress conversion and vane geometry calculations follow:

**Dzuy, N.Q., & Boger, D.V. (1985)**  
*Direct Yield Stress Measurement with the Vane Method*  
_Journal of Rheology_, 29(3), 335–347.

---

## Fabrication and Testing

All parts are fully printable on consumer FDM printers.  
The complete design has been validated on a:

**Bambu Lab A1 Mini**  
- PLA and PETG tested  
- 0.4 mm nozzle  
- Standard 0.2 mm layer height  
- No supports required for vane or housing components  
- All tolerances verified

---

## Licensing

This project uses a dual-license model:

### Hardware (STEP)
Licensed under the **CERN Open Hardware Licence v2 – Strongly Reciprocal (CERN-OHL-S)**.  
This ensures the hardware design remains freely usable, modifiable, and 
distributable, with appropriate attribution and liability protection.

See `LICENSE-HARDWARE`.

### Software (firmware, control scripts, data acquisition code)
Licensed under the **MIT License**, allowing broad reuse, including 
in commercial and closed-source applications.

See `LICENSE-SOFTWARE`.

### Safety & Liability Notice
The rheometer includes moving mechanical components (stepper-driven shaft,
rotating vane, load-cell compression components). Users are responsible for 
ensuring safe construction and operation.  
No warranty is provided, and the authors are not liable for any damage, 
injury, or misuse of the device.

---

#### AI declaration
*Generative large language models (LLMs) were used to assist in organising, formatting, and documenting the materials in this repository. All technical decisions, hardware design, and code validation were performed by the author.*
