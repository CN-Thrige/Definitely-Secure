import network, socket, time

ssid = "ITEK 2nd"          # your network name
password = "2nd_Semester_E26"   # your Wi-Fi password

wlan = network.WLAN(network.STA_IF)
wlan.active(True)
if not wlan.isconnected():
    wlan.connect(ssid, password)
    for _ in range(20):
        if wlan.isconnected():
            break
        print("Wi-Fi status:", wlan.status())
        time.sleep(1)

print("Pico network:", wlan.ifconfig())   # IP should be 10.120.0.x

for host in ("10.120.0.2", "10.120.0.3"):
    s = socket.socket()
    s.settimeout(5)
    try:
        s.connect((host, 5432))
        print(host, "OK")
    except OSError as e:
        print(host, "FAILED:", e)
    finally:
        s.close()