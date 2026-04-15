"""
Parche para el bug de MediaPipe en Windows.
Corrige: AttributeError: function 'free' not found
Ejecutar una sola vez: python patch_mediapipe.py
"""

import os
import site

# Buscar el archivo con el bug
venv_path = os.path.join("venv", "Lib", "site-packages", "mediapipe", "tasks", "python", "core")
system_paths = site.getsitepackages() if hasattr(site, "getsitepackages") else []

search_paths = [venv_path]
for sp in system_paths:
    search_paths.append(os.path.join(sp, "mediapipe", "tasks", "python", "core"))

target_file = None
for path in search_paths:
    candidate = os.path.join(path, "mediapipe_c_bindings.py")
    if os.path.exists(candidate):
        target_file = candidate
        break

if target_file is None:
    print("[ERROR] No se encontro mediapipe_c_bindings.py")
    exit(1)

print(f"[*] Archivo encontrado: {target_file}")

with open(target_file, "r", encoding="utf-8") as f:
    lines = f.readlines()

OLD_LINE = "_shared_lib.free.argtypes = [ctypes.c_void_p]"
patched = False

new_lines = []
for line in lines:
    stripped = line.rstrip()
    if OLD_LINE in stripped and "msvcrt" not in stripped:
        # Detectar la indentacion original
        indent = line[: len(line) - len(line.lstrip())]
        # Reemplazar con try/except que maneja Windows
        new_lines.append(indent + "try:\n")
        new_lines.append(indent + "    _shared_lib.free.argtypes = [ctypes.c_void_p]\n")
        new_lines.append(indent + "except AttributeError:\n")
        new_lines.append(indent + "    _free_func = ctypes.cdll.msvcrt.free\n")
        new_lines.append(indent + "    _free_func.argtypes = [ctypes.c_void_p]\n")
        new_lines.append(indent + "    _shared_lib.free = _free_func\n")
        patched = True
    else:
        new_lines.append(line)

if patched:
    with open(target_file, "w", encoding="utf-8") as f:
        f.writelines(new_lines)
    print("[OK] Parche aplicado exitosamente!")
elif any("msvcrt" in line for line in lines):
    print("[i] El parche ya fue aplicado anteriormente.")
else:
    print("[!] No se encontro el codigo esperado.")