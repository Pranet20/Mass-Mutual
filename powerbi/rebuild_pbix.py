import os
import shutil
import zipfile

def rebuild_pbix():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    src_pbix = os.path.join(base_dir, 'Corporate_Travel_Analytics.pbix')
    backup_pbix = os.path.join(base_dir, 'Corporate_Travel_Analytics.pbix.bak')
    abf_path = os.path.join(base_dir, 'Corporate_Travel_Analytics.SemanticModel', '.pbi', 'cache.abf')
    temp_pbix = os.path.join(base_dir, 'Corporate_Travel_Analytics.pbix.tmp')

    if not os.path.exists(backup_pbix):
        shutil.copy2(src_pbix, backup_pbix)

    with open(abf_path, 'rb') as f:
        abf_data = f.read()

    with zipfile.ZipFile(src_pbix, 'r') as zin, zipfile.ZipFile(temp_pbix, 'w', compression=zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            # Strip machine-locked SecurityBindings DPAPI token completely
            if item.filename == 'SecurityBindings':
                continue
            data = zin.read(item.filename)
            # Replace truncated 88KB model with full 160KB VertiPaq database
            if item.filename == 'DataModel':
                data = abf_data
            elif item.filename == '[Content_Types].xml':
                xml_text = data.decode('utf-8')
                xml_text = xml_text.replace('<Override PartName="/SecurityBindings" ContentType="" />', '')
                data = xml_text.encode('utf-8')
            zout.writestr(item, data)

    # Overwrite the original pbix
    if os.path.exists(src_pbix):
        os.remove(src_pbix)
    os.rename(temp_pbix, src_pbix)
    print(f"Successfully rebuilt {src_pbix}, size: {os.path.getsize(src_pbix)} bytes")

if __name__ == '__main__':
    rebuild_pbix()
