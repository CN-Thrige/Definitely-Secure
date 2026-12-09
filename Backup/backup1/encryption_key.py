import os 
import random


KEY_FILE = "master.key"
CHARS = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
SYMB = "!#$%&()*+,-./:<=>?@[]^_`{|}~"
COMB = CHARS + SYMB


def make_key(length=32):
    return "".join(COMB[random.randrange(len(COMB))] for _ in range(length))

if KEY_FILE in os.listdir(): #os lib
    with open(KEY_FILE, "r") as f: #r = read
        MASTER_KEY = f.read().strip()

else:
    MASTER_KEY = make_key(32)
    with open(KEY_FILE, "w") as f:
        f.write(MASTER_KEY)

def generate_data_key():
    GEN_CHARS = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
    STRONG_KEY = GEN_CHARS + SYMB
    return "".join(STRONG_KEY[random.randrange(len(STRONG_KEY))] for _ in range(32))