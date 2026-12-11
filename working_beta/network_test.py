import network, time

wlan = network.WLAN(network.STA_IF)
wlan.active(True)
wlan.config(pm=0xa11140)          # power saving off
wlan.connect("ITEK 2nd", "2nd_Semester_E26")
while wlan.ifconfig()[0] == "0.0.0.0":
    time.sleep(1)
print(wlan.ifconfig())