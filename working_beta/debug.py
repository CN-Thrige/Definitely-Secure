import socket

check =  '10.120.0.2'
def debug():
    s = socket.socket()
    s.settimeout(3)
    try:
        s.connect((check, 5432))
        print("TCP ok")
    except Exception as e:
        print("TCP error:", e)
    finally:
        s.close()