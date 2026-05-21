USERS = {
    "alice": {
        "password": "alice123",
        "role": "ai-engineer"
    },
    "bob": {
        "password": "bob123",
        "role": "systems-engineer"
    }
}


def authenticate(username: str, password: str) -> str:
    user = USERS.get(username)

    if not user:
        raise ValueError("Invalid username or password")

    if user["password"] != password:
        raise ValueError("Invalid username or password")

    return user["role"]
