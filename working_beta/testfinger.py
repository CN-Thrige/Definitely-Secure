from finger_print_reader import FingerPrintReader


fp = FingerPrintReader()          # debug off, so the output stays clean

print("Place your finger...")
while True:
    result = fp.search(timeout=10)
    if result:
        print("I am working :)  Matched fingerprint ID", result)
    else:
        print("No match (or no finger)")

        
"""
fp = FingerPrintReader(debug=True)
print("connected:", fp.begin())
if fp.begin():
    print("enrolled:", fp.get_enroll_count())
    new_id = fp.enroll(on_step=lambda n: print("place finger, sample", n))
    print("stored as ID", new_id)
    print("scan again...")
    print("match ID:", fp.search())     # 0 = no match
"""
