class User:
    def __init__(self, username, password, role):
        self.username = username
        self.password = password      # stored as a SHA-256 hash
        self.role = role              # 'owner' or 'staff'
