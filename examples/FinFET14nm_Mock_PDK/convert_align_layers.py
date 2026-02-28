import json
import os

ALIGN_PDK_PATH = "/home/a/ALIGN-public/pdks/FinFET14nm_Mock_PDK"
ALIGN_LAYERS_JSON = os.path.join(ALIGN_PDK_PATH, "layers.json")
OUTPUT_DIR = "/home/a/magical/MAGICAL/examples/FinFET14nm_Mock_PDK"

LAYER_MAP = {
    "Poly": "PO",
    "Active": "OD",
    "M1": "M1",
    "M2": "M2",
    "M3": "M3",
    "M4": "M4",
    "M5": "M5",
    "M6": "M6",
    "V0": "CO", 
    "V1": "VIA1",
    "V2": "VIA2",
    "V3": "VIA3",
    "V4": "VIA4",
    "V5": "VIA5",
    "Nselect": "NP",
    "Pselect": "PP",
    "Nwell": "NW",
    "Fin": "FIN"
}

def load_align_layers():
    with open(ALIGN_LAYERS_JSON, 'r') as f:
        data = json.load(f)
    return data

def generate_glovar(data):
    """Generates glovar.py for device_generation with FinFET rules"""
    output_path = os.path.join(OUTPUT_DIR, "glovar.py")
    abstraction = data.get("Abstraction", [])
    
    layer_dict = {}
    min_w_dict = {}
    sp_vals = {}
    
    for layer_info in abstraction:
        align_name = layer_info.get("Layer")
        if not align_name: continue
        magical_name = LAYER_MAP.get(align_name, align_name)
        gds_no = layer_info.get("GdsLayerNo")
        if gds_no is not None:
             layer_dict[magical_name] = int(gds_no)
        width_nm = layer_info.get("Width")
        if width_nm is None: width_nm = layer_info.get("WidthX")
        pitch_nm = layer_info.get("Pitch")
        if width_nm:
            min_w_dict[magical_name] = float(width_nm) / 1000.0
        if pitch_nm and width_nm:
            sp_vals[magical_name] = (float(pitch_nm) - float(width_nm)) / 1000.0

    lines = []
    lines.append("# Auto-generated glovar.py from ALIGN FinFET PDK")
    lines.append("class tsmc40_glovar:")
    lines.append("    GRID = 0.005") 
    lines.append("    layer = dict()")
    for k, v in layer_dict.items():
        lines.append(f"    layer['{k}'] = {v}")
    
    # Hardcoded extra layers for Capacitor generator
    lines.append("    layer['MOMDMY'] = 200")
    lines.append("    layer['DMEXCL'] = 201")
    lines.append("    layer['OD_25'] = 202")

    # Hardcoded extra layers for Mosfet generator
    lines.append("    layer['VTL_N'] = 203")
    lines.append("    layer['VTL_P'] = 204")
    lines.append("    layer['VTH_N'] = 205")
    lines.append("    layer['VTH_P'] = 206")
    lines.append("    layer['LVSDMY'] = 207")
    lines.append("    layer['NT_N'] = 208")

    lines.append("    min_w = dict()")
    for k, v in min_w_dict.items():
        lines.append(f"    min_w['{k}'] = {v:.4f}")
    # Hardcoded minimums
    lines.append("    min_w['SP'] = 0.05") # Spacing layer
    lines.append("    min_w['PP'] = 0.05")
    lines.append("    min_w['NP'] = 0.05")
    lines.append("    min_w['CO'] = 0.03") # If V0 missing width

    lines.append("    sp = dict()")
    for k in layer_dict.keys():
        lines.append(f"    sp['{k}'] = dict()")
        val = sp_vals.get(k, 0.05)
        lines.append(f"    sp['{k}']['{k}'] = {val:.4f}")
    lines.append("    sp['CO']['PO'] = 0.05")
    lines.append("    en = dict()")
    for k in layer_dict.keys():
        lines.append(f"    en['{k}'] = dict()")
    lines.append("    en['OD']['PO'] = 0.02")
    lines.append("    en['PO']['CO'] = 0.02")
    lines.append("    en['OD']['CO'] = 0.02") # Added
    lines.append("    en['NP']['PO'] = 0.05")
    lines.append("    en['PP']['PO'] = 0.05")
    lines.append("    en['M1']['CO'] = 0.01")
    lines.append("    en['M1']['VIA1'] = 0.01")
    lines.append("    ex = dict()")
    for k in layer_dict.keys():
        lines.append(f"    ex['{k}'] = dict()")
    lines.append("    ex['PO']['OD'] = 0.05")
    lines.append("    # Fallback Extension/Enclosure rules for Mosfet")
    lines.append("    ex['NP']['OD'] = 0.05")
    lines.append("    ex['PP']['OD'] = 0.05")
    lines.append("    en['NW']['OD'] = [0.1, 0.1]") # Seems to expect a list?
    lines.append("    en['PP']['OD'] = 0.05")
    lines.append("    en['NP']['OD'] = 0.05")
    lines.append("    NWELL_GR = 0.5")
    lines.append("    NW_OD = 0.1")
    lines.append("    NP_OD = 0.1")
    lines.append("    OD_W = 0.04") 
    lines.append("    SUB_GR = 0.5")
    lines.append("    KR_SP = 0") # Set to 0 as required by assertion
    lines.append("    datatype = dict()")
    for k in layer_dict.keys():
        lines.append(f"    datatype['{k}'] = 0")

    with open(output_path, 'w') as f:
        f.write("\n".join(lines))
    print(f"Generated {output_path}")

def generate_techfile_simple(data):
    output_path = os.path.join(OUTPUT_DIR, "techfile.simple")
    abstraction = data.get("Abstraction", [])
    
    # Create a local list of layers to sort
    all_layers = []
    for layer_info in abstraction:
        layer = layer_info.get("Layer")
        if layer in LAYER_MAP:
            layer = LAYER_MAP[layer]
        gds_no = layer_info.get("GdsLayerNo")
        if layer and gds_no is not None:
            all_layers.append({"Layer": layer, "GdsLayerNo": gds_no})
            
    # Add hardcoded extra layers
    extras = [
        ("MOMDMY", 200), ("DMEXCL", 201), ("OD_25", 202),
        ("VTL_N", 203), ("VTL_P", 204), ("VTH_N", 205), ("VTH_P", 206),
        ("LVSDMY", 207), ("NT_N", 208)
    ]
    for name, num in extras:
        all_layers.append({"Layer": name, "GdsLayerNo": num})

    # Sort by GdsLayerNo
    all_layers.sort(key=lambda x: x["GdsLayerNo"])
    
    lines = []
    for layer_info in all_layers:
         line = f"{layer_info['Layer']:<16} {layer_info['GdsLayerNo']}"
         lines.append(line)

    with open(output_path, 'w') as f:
        f.write("\n".join(lines))
        f.write("\n")
    print(f"Generated {output_path}")

def generate_mock_techfile(data):
    output_path = os.path.join(OUTPUT_DIR, "mock.techfile")
    abstraction = data.get("Abstraction", [])
    
    # Create a local list
    all_layers = []
    for layer_info in abstraction:
        layer = layer_info.get("Layer")
        if layer in LAYER_MAP:
            layer = LAYER_MAP[layer]
        gds_no = layer_info.get("GdsLayerNo")
        if layer and gds_no is not None:
            all_layers.append({"Layer": layer, "GdsLayerNo": gds_no})

    # Add hardcoded extra layers
    extras = [
        ("MOMDMY", 200), ("DMEXCL", 201), ("OD_25", 202),
        ("VTL_N", 203), ("VTL_P", 204), ("VTH_N", 205), ("VTH_P", 206),
        ("LVSDMY", 207), ("NT_N", 208)
    ]
    for name, num in extras:
        all_layers.append({"Layer": name, "GdsLayerNo": num})

    all_layers.sort(key=lambda x: x["GdsLayerNo"])

    with open(output_path, 'w') as f:
        f.write("techLayers(\n")
        f.write(" ;( techLayer       number  abbreviation     )\n")
        f.write(" ;( ---------       ------  ------------     )\n")
        for layer_info in all_layers:
            layer = layer_info.get("Layer")
            gds_no = layer_info.get("GdsLayerNo")
            f.write(f"  ( {layer:<16} {gds_no:<6} {layer:<16} )\n")
        f.write(")\n")
    print(f"Generated {output_path}")

def generate_magical_db(data):
    output_path = os.path.join(OUTPUT_DIR, "MagicalDB.json")
    abstraction = data.get("Abstraction", [])
    db = {"layer": {}}
    for layer_info in abstraction:
        layer = layer_info.get("Layer")
        if not layer: continue
        if layer in LAYER_MAP: layer = LAYER_MAP[layer]
        direction = layer_info.get("Direction")
        pitch = layer_info.get("Pitch")
        width = layer_info.get("Width")
        if pitch and width and direction:
             db["layer"][layer] = {
                 "pitch": pitch,
                 "width": width,
                 "direction": direction
             }
    with open(output_path, 'w') as f:
        json.dump(db, f, indent=4)
    print(f"Generated {output_path}")

def generate_lef(data):
    output_path = os.path.join(OUTPUT_DIR, "mock.lef")
    abstraction = data.get("Abstraction", [])
    abstraction.sort(key=lambda x: x.get("GdsLayerNo", 9999))
    with open(output_path, 'w') as f:
        f.write("VERSION 5.8 ;\n")
        f.write('BUSBITCHARS "[]" ;\n')
        f.write('DIVIDERCHAR "/" ;\n\n')
        f.write("UNITS\n")
        f.write("  CAPACITANCE PICOFARADS 1 ;\n")
        f.write("  DATABASE MICRONS 2000 ;\n")
        f.write("END UNITS\n\n")
        f.write("MANUFACTURINGGRID 0.0005 ;\n\n")
        for layer_info in abstraction:
            layer = layer_info.get("Layer")
            if not layer: continue
            if layer in LAYER_MAP: layer = LAYER_MAP[layer]
            f.write(f"LAYER {layer}\n")
            is_routing = "Pitch" in layer_info and "Width" in layer_info and "Direction" in layer_info
            is_via = layer.startswith("V") and len(layer) <= 3
            if "VIA" in layer: is_via = True
            if "Stack" in layer_info: is_via = True
            if is_routing:
                f.write("  TYPE ROUTING ;\n")
                direction = "HORIZONTAL" if layer_info.get("Direction") == "H" else "VERTICAL"
                f.write(f"  DIRECTION {direction} ;\n")
                pitch_um = float(layer_info.get("Pitch", 0)) / 1000.0
                width_um = float(layer_info.get("Width", 0)) / 1000.0
                if pitch_um == 0: pitch_um = 0.08
                if width_um == 0: width_um = 0.03
                f.write(f"  PITCH {pitch_um:.4f} ;\n")
                f.write(f"  WIDTH {width_um:.4f} ;\n")
                spacing_um = round(pitch_um - width_um, 4)
                if spacing_um <= 0: spacing_um = 0.03
                f.write(f"  SPACING {spacing_um:.4f} ;\n")
            elif is_via:
                f.write("  TYPE CUT ;\n")
                width_um = float(layer_info.get("WidthX", 32)) / 1000.0
                spacing_um = float(layer_info.get("SpaceX", 48)) / 1000.0
                f.write(f"  WIDTH {width_um:.4f} ;\n")
                f.write(f"  SPACING {spacing_um:.4f} ;\n")
            else:
                f.write("  TYPE MASTERSLICE ;\n")
            f.write(f"END {layer}\n\n")
        f.write("END LIBRARY\n")
    print(f"Generated {output_path}")

def main():
    if not os.path.exists(OUTPUT_DIR):
        os.makedirs(OUTPUT_DIR)
    data = load_align_layers()
    generate_techfile_simple(data)
    generate_mock_techfile(data)
    generate_magical_db(data)
    generate_lef(data)
    generate_glovar(data)

if __name__ == "__main__":
    main()
