"""
Utility functions for secure file path validation.
"""
import os
from flask import current_app, jsonify
from backend.config import ALLOWED_EXTENSIONS


def validate_file_path(filename):
    """
    Validate a file path securely to prevent path traversal attacks.
    Validates files in UPLOAD_FOLDER only.
    
    Args:
        filename: The filename to validate
        
    Returns:
        tuple: (file_path, error_response) where error_response is None if valid,
               or (jsonify_response, status_code) if invalid
    """
    upload_folder = current_app.config['UPLOAD_FOLDER']

    if not filename:
        return None, (jsonify({"error": "No file specified"}), 400)
    
    # Normalize the filename to prevent path traversal
    filename = os.path.basename(filename)
    
    # Validate file extension
    ext = os.path.splitext(filename)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        return None, (jsonify({"error": "Invalid file type"}), 400)
    
    # Build absolute paths
    file_path = os.path.realpath(os.path.join(upload_folder, filename))
    upload_path = os.path.realpath(upload_folder)
    
    # Ensure the file path is within the upload directory (prevent path traversal)
    if not file_path.startswith(upload_path + os.sep) and file_path != upload_path:
        return None, (jsonify({"error": "Invalid file path"}), 400)
    
    return file_path, None


def validate_mitre_file_path(file_path):
    """
    Validate a mitre PCAP file path (can be relative to PROJECT_ROOT).
    Used for datasets that may be in pcaps/techniques/ directories.
    
    Args:
        file_path: The file path (can be relative or absolute)
        
    Returns:
        tuple: (file_path, error_response) where error_response is None if valid,
               or (jsonify_response, status_code) if invalid
    """
    pcaps_root = current_app.config["PCAPS_ROOT"]

    if not file_path:
        return None, (jsonify({"error": "No file specified"}), 400)
    
    # Validate file extension
    ext = os.path.splitext(file_path)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        return None, (jsonify({"error": "Invalid file type"}), 400)
    
    # Resolve path relative to PCAPS_ROOT if not absolute
    if os.path.isabs(file_path):
        full_path = os.path.realpath(file_path)
    else:
        # Paths like "pcaps/techniques/..." are relative to the parent of PCAPS_ROOT
        # so we strip the leading "pcaps/" prefix and resolve from PCAPS_ROOT
        stripped = file_path[len("pcaps/"):] if file_path.startswith("pcaps/") else file_path
        full_path = os.path.realpath(os.path.join(pcaps_root, stripped))

        # Linux is case-sensitive: if file not found, retry with directory components lowercased
        if not os.path.isfile(full_path):
            parts = stripped.split("/")
            lower_stripped = "/".join(p.lower() for p in parts[:-1]) + "/" + parts[-1]
            alt_path = os.path.realpath(os.path.join(pcaps_root, lower_stripped))
            if os.path.isfile(alt_path):
                full_path = alt_path

    pcaps_root_real = os.path.realpath(pcaps_root)

    # Ensure the file path is within PCAPS_ROOT (prevent path traversal)
    if not full_path.startswith(pcaps_root_real + os.sep) and full_path != pcaps_root_real:
        return None, (jsonify({"error": "Invalid file path"}), 400)
    
    if not os.path.isfile(full_path):
        return None, (jsonify({"error": "File not found"}), 404)
    
    return full_path, None


def validate_file_path_auto(file_input):
    """
    Automatically detect and validate file path.
    If file contains '/' or starts with 'pcaps/', treat as mitre path.
    Otherwise, treat as simple filename in UPLOAD_FOLDER.
    
    Args:
        file_input: The file path or filename
        
    Returns:
        tuple: (file_path, error_response) where error_response is None if valid,
               or (jsonify_response, status_code) if invalid
    """
    if not file_input:
        return None, (jsonify({"error": "No file specified"}), 400)
    
    # Check if file is a dataset path (contains '/' or starts with 'pcaps/')
    if "/" in file_input or file_input.startswith("pcaps/"):
        return validate_mitre_file_path(file_input)
    else:
        # This is a simple filename in UPLOAD_FOLDER
        return validate_file_path(file_input)


