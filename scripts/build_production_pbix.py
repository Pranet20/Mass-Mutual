import subprocess
import zipfile
import io
import json
import os
import shutil

def main():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    root_dir = os.path.abspath(os.path.join(base_dir, ".."))
    
    # 1. Retrieve the proven, clean 7eb2a52 layout from git
    data_7eb = subprocess.check_output(['git', 'show', '7eb2a52:powerbi/Corporate_Travel_Analytics.pbix'])
    zin_7eb = zipfile.ZipFile(io.BytesIO(data_7eb))
    layout_bytes = zin_7eb.read('Report/Layout')
    
    # 2. Executive Color Palette for Fluent2 theme
    theme_raw = zin_7eb.read('Report/StaticResources/SharedResources/BaseThemes/Fluent2-CY26SU08.json')
    theme_json = json.loads(theme_raw.decode('utf-8'))
    exec_colors = ["#059669", "#2563EB", "#D97706", "#7C3AED", "#0D9488", "#4F46E5", "#0284C7", "#E11D48", "#1E3A8A", "#10B981"]
    theme_json["dataColors"] = exec_colors + [c for c in theme_json.get("dataColors", []) if c not in exec_colors]
    theme_bytes = json.dumps(theme_json, separators=(',', ':')).encode('utf-8')
    
    # 3. Build pristine Corporate_Travel_Analytics.pbix
    dest_pbix = os.path.join(root_dir, "powerbi", "Corporate_Travel_Analytics.pbix")
    temp_pbix = dest_pbix + ".tmp"
    
    with zipfile.ZipFile(temp_pbix, "w", compression=zipfile.ZIP_DEFLATED) as zout:
        for item in zin_7eb.infolist():
            if item.filename == "Report/Layout":
                zout.writestr(item.filename, layout_bytes)
            elif item.filename == "Report/StaticResources/SharedResources/BaseThemes/Fluent2-CY26SU08.json":
                zout.writestr(item.filename, theme_bytes)
            else:
                zout.writestr(item, zin_7eb.read(item.filename))
                
    shutil.move(temp_pbix, dest_pbix)
    root_pbix = os.path.join(root_dir, "Corporate_Travel_Analytics.pbix")
    shutil.copy2(dest_pbix, root_pbix)
    
    # 4. Build Corporate_Travel_Analytics.pbit (Template)
    src_pbit = os.path.join(root_dir, "powerbi", "Corporate_Travel_Analytics.pbit")
    temp_pbit = src_pbit + ".tmp"
    if os.path.exists(src_pbit):
        with zipfile.ZipFile(src_pbit, "r") as zin:
            with zipfile.ZipFile(temp_pbit, "w", compression=zipfile.ZIP_DEFLATED) as zout:
                for item in zin.infolist():
                    if item.filename == "Report/Layout":
                        zout.writestr(item.filename, layout_bytes)
                    elif item.filename == "Report/StaticResources/SharedResources/BaseThemes/Fluent2-CY26SU08.json":
                        zout.writestr(item.filename, theme_bytes)
                    else:
                        zout.writestr(item, zin.read(item.filename))
        shutil.move(temp_pbit, src_pbit)
        root_pbit = os.path.join(root_dir, "Corporate_Travel_Analytics.pbit")
        shutil.copy2(src_pbit, root_pbit)
        
    # 5. Synchronize to user's Downloads folder
    for fn in ["Corporate_Travel_Analytics.pbix", "Corporate_Travel_Analytics (1).pbix", "Corporate_Travel_Analytics (2).pbix"]:
        dest = os.path.expanduser(f"~\\Downloads\\{fn}")
        try:
            shutil.copy2(dest_pbix, dest)
            print(f"Synchronized: {dest}")
        except Exception as e:
            print(f"Notice: {e}")
            
    print(f"SUCCESS: Assembled production-grade PBIX: {dest_pbix} ({os.path.getsize(dest_pbix)} bytes)")

if __name__ == "__main__":
    main()
