import os, re

def validate_file(p):
    if not p or not os.path.isfile(p): raise ValueError("Please choose an existing file")

def validate_password(pw, min_len=8):
    if len(pw) < min_len: raise ValueError(f"Password must be at least {min_len} characters")

def validate_name(n):
    if not re.fullmatch(r"[\w-]{1,40}", n or ""): raise ValueError("Key name: letters, digits, _ or - only")

def validate_folder(p):
    if not p or not os.path.isdir(p): raise ValueError("Please choose an existing folder")
