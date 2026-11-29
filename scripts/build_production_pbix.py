import os
import shutil
import zipfile
import subprocess
import io

def main():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    root_dir = os.path.abspath(os.path.join(base_dir, ".."))
    powerbi_dir = os.path.join(root_dir, "powerbi")
    
    pbix_path = os.path.join(powerbi_dir, "Corporate_Travel_Analytics.pbix")
    abf_path = os.path.join(powerbi_dir, "Corporate_Travel_Analytics.SemanticModel", ".pbi", "cache.abf")
    
    # 1. Retrieve the complete, fully-bound 5-page layout package from 0144653
    data_014 = subprocess.check_output(['git', 'show', '0144653:powerbi/Corporate_Travel_Analytics.pbix'])
    z_014 = zipfile.ZipFile(io.BytesIO(data_014))
    
    with open(abf_path, "rb") as f:
        abf_data = f.read()
        
    # 2. Build production Corporate_Travel_Analytics.pbix
    temp_pbix = pbix_path + ".tmp"
    with zipfile.ZipFile(temp_pbix, "w", compression=zipfile.ZIP_DEFLATED) as zout:
        for item in z_014.infolist():
            # Inject full VertiPaq data model
            if item.filename == "DataModel":
                zout.writestr("DataModel", abf_data)
            # Strip DPAPI machine-locked SecurityBindings
            elif item.filename == "SecurityBindings":
                continue
            # Clean Content_Types
            elif item.filename == "[Content_Types].xml":
                xml = z_014.read(item.filename).decode("utf-8")
                xml = xml.replace('<Override PartName="/SecurityBindings" ContentType="" />', '')
                zout.writestr(item.filename, xml.encode("utf-8"))
            else:
                zout.writestr(item.filename, z_014.read(item.filename))
                
    shutil.move(temp_pbix, pbix_path)
    root_pbix = os.path.join(root_dir, "Corporate_Travel_Analytics.pbix")
    shutil.copy2(pbix_path, root_pbix)
    
    # 3. Build matching Corporate_Travel_Analytics.pbit
    src_pbit = os.path.join(powerbi_dir, "Corporate_Travel_Analytics.pbit")
    if os.path.exists(src_pbit):
        temp_pbit = src_pbit + ".tmp"
        with zipfile.ZipFile(src_pbit, "r") as zin:
            with zipfile.ZipFile(temp_pbit, "w", compression=zipfile.ZIP_DEFLATED) as zout:
                for item in zin.infolist():
                    if item.filename == "Report/Layout":
                        zout.writestr(item.filename, z_014.read("Report/Layout"))
                    elif item.filename == "SecurityBindings":
                        continue
                    else:
                        zout.writestr(item, zin.read(item.filename))
        shutil.move(temp_pbit, src_pbit)
        root_pbit = os.path.join(root_dir, "Corporate_Travel_Analytics.pbit")
        shutil.copy2(src_pbit, root_pbit)
        
    print(f"SUCCESS: Assembled production-grade PBIX: {pbix_path} ({os.path.getsize(pbix_path)} bytes)")

if __name__ == "__main__":
    main()
