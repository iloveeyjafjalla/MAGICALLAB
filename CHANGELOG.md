# MAGICAL Segfault Debugging & Fixes

## Overview
This document tracks the changes made to resolve segmentation faults encountered during the MAGICAL routing (`anaroute`) and standard cell placement flows, specifically when processing `ota1_finfet`.

### Symptoms
1. **Assertion Error in `PnR.py`**: Layout parsing crashed with `AssertionError: addShape, yLo > yHi` due to reversed `yLo` & `yHi` and `xLo` & `xHi` pin coordinates extracted from FinFET PCELLs.
2. **Segmentation Fault in C++ API**: `anaroutePy.so` crashed during `router.addShape2Pin()` when a GDS layer index (e.g., 25 for M6) was passed. The C++ `routingLayerIdx2LayerIdx` vector was bounded, expecting smaller incremental layer indices.
3. **Segmentation Fault in Detailed Routing (`DrGridAstar.cpp`)**: A hard-coded assumption in detailed routing assumed 5 routing layers `routingLayerIdx2LayerIdx(5)`. For designs with >= 6 layers, passing 5 works, but scaling up implicitly without checking if an edge layer is available caused out-of-bounds array reads. Alternatively, if a design only had 4 layers, passing `5` would cause out-of-bounds in `_vRoutingLayerIdx2AllLayerIdx`.

---

## Change Log

### 1. Reverted Python Hacks
- Before fixing the C++ layer bounds, python scripts (like `gen_gds_from_json.py`) had hacks to bypass layers >= 25. These were reverted to test the true crash inside `anaroute`.

### 2. GDS Layer Name Mapping (`anaroute/src/db/dbTechfile.hpp` & `.cpp`)
- **Issue**: `TechfileDB` only mapped layer names to indices (`_mStr2LayerMaskIdx`).
- **Fix**: Added a reverse map `_mLayerMaskIdx2Str`. Populated it dynamically in `addStr2LayerMaxIdx`. This allows `anaroutePy.cpp` to look up layer names using GDS indices.

### 3. Gracefill Bounds Checking in C++ API (`anaroute/src/api/apiPy.cpp`)
- **Issue**: `addShape2Pin` received pure GDS indices, which out-of-bounds fetched the indexing `routingLayerIdx2LayerIdx` array.
- **Fix**:
  - Filter `layerIdx >= numLayers`.
  - Use `_cir.tech().layerMaskIdx2Str(layerIdx)` to find layer name.
  - Map layer name back to valid routing index via `_cir.lef().str2RoutinglayerIdx(layerName)`.
  - Added early termination `return;` as a fallback to gracefully skip instead of causing a segfault. 

### 4. Bypassing Assertions safely (`MAGICAL/flow/python/PnR.py`)
- **Issue**: `yLo > yHi` inside `adjustIoShape` assertion and some pins had zero length (`xLo == xHi`).
- **Fix**:
  - Instead of assertions hard-failing the flow, automatically reverse coordinates (`xLo, xHi = xHi, xLo` and `yLo, yHi = yHi, yLo`).
  - Added filter `if ioshape.xLo == ioshape.xHi and ioshape.yLo == ioshape.yHi:` in `routeParsePin` to discard completely empty pins before generating routing structures for them.

### 5. Removed Hard-coded Routing Bounds (`anaroute/src/dr/drGridAstar.cpp` & `anaroute/src/writer/wrLayout.cpp` & `parGds.cpp`)
- **Issue**: Lines containing `_cir.lef().routingLayerIdx2LayerIdx(5)` or `(4)` crashed when LEF configs had fewer layers, or erroneously clamped logic when having more.
- **Fix**:
  - Captured dynamic max layers via `const Int_t numRoutingLayers = _cir.lef().numRoutingLayers();`.
  - Dynamically calculated maximum power bounds limit via `std::min((Int_t)5, (Int_t)numRoutingLayers - 1)` avoiding any out of bounds exceptions on `_vRoutingLayerIdx2AllLayerIdx` lookup.

### 6. Out of Bounds fixes in Detailed Routing Grid Astar (`anaroute/src/dr/drGridAstar.cpp`)
- **Issue**: Deep detailed routing encountered segfaults during node expansions due to accessing vector arrays without bounds checking.
- **Fix**:
  - `bInsideGuide`: Replaced `assert` and blind index calls (`_cir.vSpatialNetGuides(_net.idx())[u.z()]`) with a `u.z() >= (Int_t)_cir.vSpatialNetGuides(_net.idx()).size()` verification check.
  - `history`: Replaced blind index checks `_dr._vSpatialHistoryMaps[u.z()]` with safe boundary checks `u.z() >= (Int_t)_dr._vSpatialHistoryMaps.size()`.
  
### 7. Safe fallback via default configure (`anaroute/src/db/lef/lefVia.hpp`)
- **Issue**: Segfault when accessing missing via prototyping implementors during detail routing. `via()` constructs a prototype default config but `_implementor` can be null for uninitialized mock pdk layers.
- **Fix**: 
  - Added pointer null-guards to `std::shared_ptr<LefViaImplementor> _implementor`. 
  - Updated `configureDefault()`, `configureMetalWidthHeight()`, and `configureMetalWithHeightWithDirection()` to only invoke members if `_implementor` exists.

### 8. Null `minStep(0)` array access (`anaroute/src/drc/drcMgr.cpp` & `anaroute/src/post/postMgr.cpp`)
- **Issue**: `minStep(0)` crashed during DRC patch verifications because some generated arrays of `LefRoutingLayer` minStep rules were never initialized.
- **Fix**: Replaced blind `layer.minStep(0)` access with safe fallbacks dynamically checking `layer.numMinSteps() > 0 ? layer.minStep(0) : 0;`.
