import time
from machine import UART, Pin


class FingerPrintReader:
    # ID809 command codes

    CMD_TEST_CONNECTION = 0x0001
    CMD_GET_IMAGE = 0x0020
    CMD_FINGER_DETECT = 0x0021
    CMD_STORE_CHAR = 0x0040
    CMD_DEL_CHAR = 0x0044
    CMD_GET_EMPTY_ID = 0x0045
    CMD_SEARCH = 0x0063
    CMD_GENERATE = 0x0060
    CMD_MERGE = 0x0061
    CMD_COLLECTION = 0x0023

    def __init__(self):
        self.uart = UART(1, baudrate=115200, tx=Pin(4), rx=Pin(5))

    def send_command(self, command, data=b""):

        if len(data) > 16:
            raise ValueError("Command data cannot exceed 16 bytes")

        packet = bytearray(26)

        # Packet header
        packet[0] = 0x55
        packet[1] = 0xAA

        # Command ID (little-endian)
        packet[4] = command & 0xFF
        packet[5] = (command >> 8) & 0xFF

        # Data length (little-endian)
        packet[6] = len(data) & 0xFF
        packet[7] = (len(data) >> 8) & 0xFF

        # Command data
        packet[8:8 + len(data)] = data

        # Checksum
        checksum = 0xFF + sum(packet[2:8]) + sum(data)

        packet[24] = checksum & 0xFF
        packet[25] = (checksum >> 8) & 0xFF

        # Send packet
        time.sleep_ms(10)
        self.uart.write(packet)


    def read_response(self, timeout_ms=1000): #timeout_ms=1000 means the function waits a maximum of 1000 milliseconds (1 second) for a response

        #start records the current time
        start = time.ticks_ms()

        #header_found tracks the response header
        header_found = False

        #previous_byte remembers the previous byte was 0xAA
        previous_byte = False

        # Wait for response
        time.sleep_ms(100)

        while time.ticks_diff(time.ticks_ms(), start) < timeout_ms:

            if self.uart.any(): #self.uart.any() checks if data is available
                received = self.uart.read(1) #self.uart.read(1) reads 1 byte from the sensor
                
                if received:
                    current_byte = received[0]

                    if previous_byte and current_byte == 0x55:
                        header_found = True
                        break

                    previous_byte = current_byte == 0xAA
            
            time.sleep_ms(1)

        #This tells the rest of the program that no valid response was received
        if not header_found:
            return None

        #creates an empty bytearray.
        response = bytearray()

        while len(response) < 24:
            #2 bytes for the header, which was read earlier
            #24 remaining bytes
            #26 in total 
            if self.uart.any(): #checks how many bytes are available
                received = self.uart.read(24 - len(response)) #reads the available bytes, up to the number still needed

                if received:
                    response.extend(received) #adds the bytes to the existing bytearray
        
            #This prevents the Pico from waiting forever if the sensor stops sending data.
            if time.ticks_diff(time.ticks_ms(), start) >= timeout_ms:
                return None
            
            time.sleep_ms(1)

        #This adds the 2 header bytes back to the beginning 
        response = bytearray([0xAA, 0x55]) + response

        #The return code tells the sensor successfully executed the command
        return_code = response[8] | (response[9] << 8)  

        #The checksum is stored in the final two bytes
        received_checksum = response[24] | (response[25] << 8)
        
        #calculate the checksum
        checksum = (0xFF + sum(response[2:24])) & 0xFFFF
        
        if checksum != received_checksum:
            #If the calculated checksum doesn't match the sensor's checksum, the packet is considered invalid
            return None

        return return_code, response[10:24]

    def is_connected(self):
        
        #Tells the sensor to test the connection
        self.send_command(self.CMD_TEST_CONNECTION) 

        #calls  existing response function and stores its result
        response = self.read_response()

        #If no response arrived, the connection test fails.
        if response is None:
            return False

        #The first element of our returned tuple is the sensor's return code
        if response[0] == 0:
            return True

        return False

    def finger_detect(self): #Sends the detection command.
        self.send_command(self.CMD_FINGER_DETECT)

        response = self.read_response()

        if response is None:
            return None

        if response[0] == 0:
            return response[1][0] == 1

        return None

    def get_image(self): #Tells the sensor to capture a fingerprint image.
        self.send_command(self.CMD_GET_IMAGE)

        response = self.read_response()

        if response is None:
            return False

        return response[0] == 0

    def generate_template(self, buffer_id):
        """After capturing a fingerprint image, the sensor must convert it into a fingerprint template."""
        data = bytes([buffer_id, 0])

        self.send_command(self.CMD_GENERATE, data)

        response = self.read_response()

        if response is None:
            return False

        return response[0] == 0

    def wait_for_finger_release(self):

        while self.finger_detect() is True:
            time.sleep_ms(100)

        return True

    def collect_sample(self, buffer_id):

        while self.finger_detect() is not True:
            time.sleep_ms(100)

        if not self.get_image():
            return False

        if not self.generate_template(buffer_id):
            return False

        self.wait_for_finger_release()

        return True

    def enroll_fingerprint(self, fingerprint_id):
        samples = 0

        while samples < 3:

            if self.collection_fingerprint(10):

                samples += 1

                self.wait_for_finger_release()

        self.store_fingerprint(fingerprint_id)

    def store_fingerprint(self, fingerprint_id):

        data = bytes([fingerprint_id])

        self.send_command(self.CMD_STORE_CHAR, data)

        response = self.read_response()

        if response is None:
            return False

        return response[0] == 0

    def collection_fingerprint(self, timeout):

        data = bytes([timeout, 0])

        self.send_command(self.CMD_COLLECTION, data)

        response = self.read_response()

        if response is None:
            return False

        return response[0] == 0

    def search_fingerprint(self):

        self.send_command(self.CMD_SEARCH)

        response = self.read_response()

        if response is None:
            return None

        if response[0] == 0:
            return response[1][0]

        return None