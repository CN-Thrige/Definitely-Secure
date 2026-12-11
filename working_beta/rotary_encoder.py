from machine import Pin
import time


class RotaryEncoder:

    def __init__(self):
        """
        CLK=Detects rotation
        DT=Determines rotation direction
        SW=Detects button presses
        """

        self.clk = Pin(14, Pin.IN, Pin.PULL_UP)
        self.dt = Pin(15, Pin.IN, Pin.PULL_UP)
        self.sw = Pin(19, Pin.IN, Pin.PULL_UP)

        #initial states
        """
        not pressed = 1 (HIGH)
        Pressed = 0 (LOW) 
        """
        self.last_clk = self.clk.value() 
        #position initialization
        self.position = 0

    def rotate_clockwise(self):
        self.position += 1

    def rotate_counterclockwise(self):
        self.position -= 1

    
    def limit_position(self, max_position):
        if self.position > max_position:
            self.position = 0

        elif self.position < 0:
            self.position = max_position
    
    def get_position(self):
        return self.position
    
    def read_rotation(self,max_position):
        #new state

        current_clk = self.clk.value()

        if self.last_clk == 1 and current_clk == 0:   
            #error handling
         
            current_dt= self.dt.value()

            if current_clk == current_dt:
                self.rotate_clockwise()

            else:
                self.rotate_counterclockwise()

        self.last_clk = current_clk
        self.limit_position(max_position)
        return self.position

    def read_button(self):
        
        if self.sw.value()==0: #button is pressed
            time.sleep_ms(30)

            if self.sw.value() == 0:
                while self.sw.value() == 0:
                    time.sleep_ms(10)
                return True
        else:
            return False

