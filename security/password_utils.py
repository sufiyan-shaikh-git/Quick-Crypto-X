import secrets, string

def strength(pw):
    """Returns (score 0-4, label)."""
    s = (len(pw) >= 8) + (len(pw) >= 12) + (any(c.isdigit() for c in pw) and any(c.isalpha() for c in pw)) \
        + (any(c in string.punctuation for c in pw) and any(c.isupper() for c in pw))
    return s, ["Very weak", "Weak", "Fair", "Good", "Strong"][s]

def generate(n=20):
    chars = string.ascii_letters + string.digits + "!@#$%^&*-_"
    return "".join(secrets.choice(chars) for _ in range(n))
