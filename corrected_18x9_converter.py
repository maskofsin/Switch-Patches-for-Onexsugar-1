#!/usr/bin/env python3
"""
CORRECTED 18:9 CONVERTER - WIDESCREEN FOLDERS ONLY
ONLY processes files in ultrawide/widescreen folders
Leaves FPS, graphics, and other mods untouched
"""

import re
import struct
import shutil
from pathlib import Path
from datetime import datetime

TARGET_DIR = r"C:\Users\Joao Pedro\Documents\WSP"
BACKUP_DIR = "_18x9_conversion_corrected"
TARGET_RESOLUTION = (2160, 1080)

# STRICT folder filtering - ONLY these folders
WIDESCREEN_FOLDER_KEYWORDS = [
    'ultrawide', 'ultra wide', 'ultra-wide',
    'widescreen', 'wide screen', 'wide-screen',
    '21:9', '21.9', '219',  # 21:9 variants
    '16:9', '16.9', '169',   # 16:9 variants  
    '4:3', '4.3', '43',      # 4:3 variants
    # Resolution patterns in folder names
    '3440x1440', '2560x1080', '3840x1600',  # 21:9 resolutions
    '1920x1080', '2560x1440', '3840x2160',  # 16:9 resolutions
    '1600x1200', '1280x960', '1024x768',    # 4:3 resolutions
]

# NON-widescreen folders to AVOID
NON_WIDESCREEN_KEYWORDS = [
    'fps', 'frame', 'performance', 'speed',
    'graphic', 'texture', 'lod', 'shadow', 'lighting',
    'cheat', 'trainer', 'mod menu',
    'audio', 'sound', 'music',
    'save', 'profile', 'gameplay',
]

def is_widescreen_folder(folder_path):
    """STRICT check: Only returns True for actual widescreen folders"""
    folder_name = folder_path.name.lower()
    
    # First, check for NON-widescreen indicators (exclude these)
    for keyword in NON_WIDESCREEN_KEYWORDS:
        if keyword in folder_name:
            return False
    
    # Then check for widescreen indicators
    for keyword in WIDESCREEN_FOLDER_KEYWORDS:
        if keyword in folder_name:
            return True
    
    # Additional check: folder name contains resolution pattern
    if re.search(r'\d{3,4}[x×]\d{3,4}', folder_name):
        # Check if it's a widescreen aspect ratio
        match = re.search(r'(\d{3,4})[x×](\d{3,4})', folder_name)
        if match:
            width, height = int(match.group(1)), int(match.group(2))
            aspect = width / height
            # Only accept widescreen aspect ratios
            if 1.3 <= aspect <= 2.5:  # 4:3 to 21:9 range
                return True
    
    return False

def hex_le_to_int(hex_str):
    if len(hex_str) != 4: return None
    try: return int(hex_str[2:4] + hex_str[0:2], 16)
    except: return None

def int_to_hex_le(value):
    try: return f"{value:04X}"[2:4] + f"{value:04X}"[0:2]
    except: return None

def convert_file(filepath, backup_base):
    """Convert a single file - only called if in widescreen folder"""
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Skip if already converted
        if '@maskofsin' in content and '2160x1080' in content:
            return False, ["Already 18:9"], "skipped"
        
        # Get original resolution
        res_match = re.search(r'(\d{3,4})[x×](\d{3,4})', content)
        if not res_match:
            return False, ["No resolution found"], "skip"
        
        orig_width, orig_height = int(res_match.group(1)), int(res_match.group(2))
        
        lines = content.split('\n')
        new_lines = []
        changes = []
        
        for line in lines:
            new_line = line.rstrip('\r')
            
            # Update text
            if '21:9' in new_line and '18:9' not in new_line:
                new_line = new_line.replace('21:9', '18:9 (from 21:9)')
                changes.append("21:9 → 18:9")
            if '16:9' in new_line and '18:9' not in new_line:
                new_line = new_line.replace('16:9', '18:9 (from 16:9)')
                changes.append("16:9 → 18:9")
            
            # Update resolution in comments
            old_res = f"{orig_width}x{orig_height}"
            if old_res in new_line and '2160x1080' not in new_line:
                new_line = new_line.replace(old_res, '2160x1080')
                changes.append(f"Res: {old_res} → 2160x1080")
            
            # Convert hex values
            hex_match = re.match(r'^([0-9A-F]{8})\s+([0-9A-F]{4})(\s*//.*)?$', new_line, re.I)
            if hex_match:
                addr, val, cmt = hex_match.group(1), hex_match.group(2).upper(), hex_match.group(3) or ''
                actual_val = hex_le_to_int(val)
                
                if actual_val is not None:
                    # Check if width or height
                    if abs(actual_val - orig_width) <= 50:
                        new_val = int(round(actual_val * (2160 / orig_width)))
                        new_hex = int_to_hex_le(new_val)
                    elif abs(actual_val - orig_height) <= 50:
                        new_hex = int_to_hex_le(1080)
                    else:
                        new_val = int(round(actual_val * (2160 / orig_width)))
                        new_hex = int_to_hex_le(new_val)
                    
                    if new_hex and new_hex != val:
                        new_line = f"{addr} {new_hex}{cmt}"
                        changes.append(f"Hex: {val} → {new_hex}")
            
            new_lines.append(new_line)
        
        # Update attribution
        new_content = '\n'.join(new_lines)
        old_attrib = "@Fl4sh_#9174\nhttps://github.com/Fl4sh9174"
        new_attrib = """Original widescreen patch by:
@Fl4sh_#9174
https://github.com/Fl4sh9174

18:9 (2160x1080) Patch by:
@maskofsin
https://github.com/maskofsin"""
        
        if old_attrib in new_content:
            new_content = new_content.replace(old_attrib, new_attrib)
            changes.append("Updated attribution")
        
        if not changes:
            return False, ["No changes needed"], "unchanged"
        
        # Backup and write
        backup_path = backup_base / filepath.relative_to(Path(TARGET_DIR))
        backup_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(filepath, backup_path)
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(new_content)
        
        return True, changes, "converted"
        
    except Exception as e:
        return False, [f"Error: {str(e)}"], "error"

def main():
    print("CORRECTED 18:9 CONVERTER - WIDESCREEN FOLDERS ONLY")
    print("=" * 80)
    print("STRICTLY processes only ultrawide/widescreen folders")
    print("Leaves FPS, graphics, and other mods UNTOUCHED")
    print("=" * 80)
    
    wsp_path = Path(TARGET_DIR)
    
    # Find ALL widescreen folders
    print("Scanning for widescreen folders...")
    all_folders = []
    for folder in wsp_path.rglob("*"):
        if folder.is_dir() and is_widescreen_folder(folder):
            all_folders.append(folder)
    
    print(f"Found {len(all_folders)} widescreen folders")
    
    # Find files in those folders only
    extensions = ['.pchtxt', '.txt']
    files_to_process = []
    
    for folder in all_folders:
        for ext in extensions:
            files_to_process.extend(folder.rglob(f"*{ext}"))
    
    print(f"Found {len(files_to_process)} files in widescreen folders")
    
    # Show sample
    if files_to_process:
        print("\nSample widescreen folders found:")
        folders_shown = set()
        for filepath in files_to_process[:10]:
            folder = filepath.parent
            if str(folder) not in folders_shown:
                print(f"  • {folder.relative_to(wsp_path)}")
                folders_shown.add(str(folder))
        if len(all_folders) > 10:
            print(f"  • ... and {len(all_folders)-10} more folders")
    
    if not files_to_process:
        print("No widescreen patch files found!")
        return
    
    # Create backup and process
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_base = wsp_path / f"{BACKUP_DIR}_{timestamp}"
    backup_base.mkdir(parents=True, exist_ok=True)
    
    print(f"\nProcessing {len(files_to_process)} files...")
    print("-" * 80)
    
    results = {'converted': 0, 'skipped': 0, 'unchanged': 0, 'errors': 0}
    
    for i, filepath in enumerate(files_to_process, 1):
        folder_name = filepath.parent.name[:30]
        
        print(f"[{i:04d}/{len(files_to_process):04d}] {folder_name:30s}")
        print(f"       File: {filepath.name}")
        
        success, messages, status = convert_file(filepath, backup_base)
        results[status] = results.get(status, 0) + 1
        
        if success:
            print(f"       ✓ Converted")
            results['converted'] += 1
        else:
            print(f"       - {messages[0]}")
        
        if i % 25 == 0:
            print(f"       --- {i} files processed ---")
    
    print("-" * 80)
    print(f"\nCONVERTED: {results['converted']}")
    print(f"SKIPPED:   {results['skipped']}")
    print(f"UNCHANGED: {results['unchanged']}")
    print(f"ERRORS:    {results['errors']}")
    print(f"\nBackup: {backup_base.name}")

if __name__ == "__main__":
    main()