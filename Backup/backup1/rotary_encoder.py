from machine import Pin

class RotaryEncoder:

    def __init__(self, clk_pin, dt_pin, sw_pin):
        """
        CLK=Detects rotation
        DT=Determines rotation direction
        SW=Detects button presses
        """

        self.clk = Pin(clk_pin, Pin.IN)
        self.dt = Pin(dt_pin, Pin.IN)
        self.sw = Pin(sw_pin, Pin.IN, Pin.PULL_UP) #not pressed, if 0 then pressed? 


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

        if max_position < 0:
            self.position = 0
            return

        elif self.position < 0:
            self.position = 0

        elif self.position > max_position:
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
            return True

        else:
            return False

