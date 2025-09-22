import socket
class thisSocket:
    def __init__(self, host, port):
        self.host = host
        self.port = port
        self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.socket.connect((self.host, self.port))

    def check_send(self, data):
        try:
            int(data)
            if len(data) == 4:
                data =  int(data)
                self.send(data)
                print("Data sent:", data)
                return True
            else:
                print("Data length must be 4")
            return False
        except ValueError:
            print("Data is not valid")
            return False
        
    def send(self, data):
        self.socket.sendall(data)

    def close(self):
        self.socket.close()