#!/usr/bin/python3
# SPDX-FileCopyrightText: 2020 Richard Albritton for Adafruit Industries
#
# SPDX-License-Identifier: MIT
"""
target for steve app
background is map.bmp
3 buttons across top
print adt temp as text in middle of display, ok
touchscreen, ok
if touched, change neopixel to button color, ok
one view, root only
"""
import time                             # for time.sleep()
import board
import displayio
import terminalio                      # Displays text in a TileGrid
#import busio                           # probably not needed
from adafruit_display_text import label
from adafruit_pyportal import PyPortal  # not necessarily needed
import adafruit_touchscreen
import neopixel
from analogio import AnalogIn           # for light sensor
import adafruit_adt7410                 # for temp sensor
from adafruit_button import Button
from adafruit_bitmap_font import bitmap_font    #for fonts
from adafruit_display_text.label import Label
import supervisor                           # for enable/disable autoreload
import math                                 # for log()

supervisor.runtime.autoreload = False       # False stops autoreload


# =============== Creating a color dictionary
color_info = {
    "WHITE": 0xFFFFFF,
    "RED": 0xFF0000,
    "YELLOW": 0xFFFF00,
    "GREEN": 0x00FF00, #008000
    "BLUE": 0x0000FF,
    "PURPLE": 0xFF00FF, #800080
    "BLACK": 0x000000
}
# to get a hex color, use color=color_info.get('BLACK')
pixel = neopixel.NeoPixel(board.NEOPIXEL, 1, brightness=1)

# ================================
def sensor_data():
    light_sensor_pin = AnalogIn(board.LIGHT)
    #print(f"light sensor: {light_sensor_pin.value}")
    light_sensor = light_sensor_pin.value
    try:
        # attempt to init. the temperature sensor
        i2c_bus = board.I2C()
        #i2c_bus = busio.I2C(board.SCL, board.SDA)
        adt = adafruit_adt7410.ADT7410(i2c_bus, address=0x48)
        adt.high_resolution = True
    except ValueError:
    # Did not find ADT7410. Probably running on Titano or Pynt
        adt = None
        print(f"temp sensor: {adt.temperature}")
    light_sensor_pin.deinit()
    return light_sensor, adt.temperature


# ===================== Make the display context
pyportal= PyPortal() #kills the startup sound and pyportal splash icon
pyportal.set_background("/images/loading.bmp")  # Display an image until the loop starts

display = board.DISPLAY
splash = displayio.Group()
display.rotation = 0 #just in case

#board.DISPLAY.root_group = splash # or either line is ok
#display.root_group = splash # should this be here or later

#  ====================== Backlight function
# Value between 0 and 1 where 0 is OFF, 0.5 is 50% and 1 is 100% brightness.
def set_backlight(val):
    val = max(0, min(1.0, val))
    try:
        board.DISPLAY.auto_brightness = False
    except AttributeError:
        pass
    board.DISPLAY.brightness = val

# =============== Define touchscreen pins
# Define screen size
SCREEN_WIDTH = 320
SCREEN_HEIGHT = 240

ts = adafruit_touchscreen.Touchscreen(
    board.TOUCH_XL,
    board.TOUCH_XR,
    board.TOUCH_YD,
    board.TOUCH_YU,
    #samples = 1000, # need to chek how to set this correctly default is 4
    #z_threshold = 10000, # default = 10000
    calibration=((5200, 59000), (5800, 57000)),  # Replace with your calibration values
    size=(SCREEN_WIDTH, SCREEN_HEIGHT),
    )

# ===================== This will handle switching Images and Icons
def set_image(group, filename):
    """Set the image file for a given goup for display.
    This is most useful for Icons or image slideshows.
        :param group: The chosen group
        :param filename: The filename of the chosen image
    """
    print("Set image to ", filename)
    if group:
        group.pop()

    if not filename:
        return  # we're done, no icon desired

    image = displayio.OnDiskBitmap(filename)
    image_sprite = displayio.TileGrid(image, pixel_shader=image.pixel_shader)
    group.append(image_sprite)

# ==== SET DISPLAYIO & SPLASH ============
bg_group = displayio.Group()
splash.append(bg_group)
set_image(bg_group, "/images/BGimage.bmp")
#set_image(bg_group, "map.bmp")

# ====================== Draw a green background
color_bitmap = displayio.Bitmap(320, 240, 1)
color_palette = displayio.Palette(1)
color_palette[0] = color_info.get('GREEN')  # 0x00FF00 Bright Green, color=color_info.get('BLACK')
bg_sprite = displayio.TileGrid(color_bitmap, pixel_shader=color_palette, x=0, y=0)
splash.append(bg_sprite)

# ======================= Draw a smaller inner rectangle ======
inner_bitmap = displayio.Bitmap(280, 200, 1)
inner_palette = displayio.Palette(1)
inner_palette[0] = 0xAA0088  # Purple
inner_sprite = displayio.TileGrid(inner_bitmap, pixel_shader=inner_palette, x=20, y=20)
splash.append(inner_sprite)

# ==================== set up fonts ======
font = bitmap_font.load_font("/fonts/Helvetica-Bold-16.bdf")
font.load_glyphs(b"abcdefghjiklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ1234567890- ()")
font1 = bitmap_font.load_font("/fonts/Arial-12.bdf")
font1.load_glyphs(b"abcdefghjiklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ1234567890- ()")
font2 = bitmap_font.load_font("/fonts/helvB12.bdf")
font2.load_glyphs(b"abcdefghjiklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ1234567890- ()")

# ======================== Draw a label ===========
text_group = displayio.Group(scale=3, x=57, y=130)
text = "Hello World!\nPick a button"
text_area = label.Label(terminalio.FONT, text=text, color=0xFFFF00)
text_group.append(text_area)  # Subgroup for text scaling
splash.append(text_group)

buttons = []
TAB_BUTTON_Y = 0
TAB_BUTTON_HEIGHT = 40
TAB_BUTTON_WIDTH = int(SCREEN_WIDTH / 3)


state_names = [
                ["For Blue", "Blue selected"],      #[0,0] or [0,1]
                ["For Green", "Green selected"],    #[1,0] or [1,1]
                ["For Yellow", "Yellow selected"],  #[2,0] or [2,1]
                ["For Purple", "Purple selected"],  #[3,0] or [3,1]
                ["For White", "White selected"],    #[4,0] or [4,1]
                ["For Red", "Red selected"],        #[5,0] or [5,1]
                ]

# === check selected state and update on button push ==========

bit_position = 0
old_bitset=0

def selected_state(bitset): # ==== button selection passed in
    global old_bitset    # setup to stop flickering
    if bitset == 0:     # === no one is selected
        #print("no selection ")
        return
    if bitset == old_bitset:      # no selection change
        return
    old_bitset = bitset

    #print(f"bit_position value before loop {bit_position}")
    for i, b in enumerate(buttons):     # i iterates 0 - 5
        #print(f"i= {i}")
        if i == (bit_position-1):   # skip it
            b.selected = True
            b.label = state_names[i][1]
            #print(f"excluded = {i} btn = {b.selected}")
            continue            # set to True and all others are False
        b.selected = False
        b.label = state_names[i][0]
        #print(f"index = {i} btn = {b.selected}, label: {b.label}")


# ================= Create a button
#my_button = Button(x=100, y=100, width=80, height=40,label="My Button", label_font=font)
my_button = Button(
    x = 0,
    y = 10,
    width = TAB_BUTTON_WIDTH,
    height = TAB_BUTTON_HEIGHT,
    label="For Blue",
    style=Button.SHADOWROUNDRECT,
    label_font=font2,
    selected_fill = (0, 0, 255),        # (R,G,B) button fill when selected
    selected_outline = (255, 0, 0),     # red   button outline color
    selected_label = 0x00FF00,          # green
    fill_color = 0xFFFF00,             # green 0xFFFF00 is yellow, default fill unselected
    outline_color = 0xFF0000,          # red default outline color unselected
    label_color = 0xFF0000             # red
    )    #label_font=terminalio.FONT
buttons.append(my_button)

button_view2 = Button(
    x=TAB_BUTTON_WIDTH,  # Start after width of a button
    y=10,
    width=TAB_BUTTON_WIDTH,
    height=TAB_BUTTON_HEIGHT,
    label="For Green",
    style=Button.SHADOWROUNDRECT,
    label_font=font,
    label_color=0xFF7E00,
    fill_color=0x5C5B5C,
    outline_color=color_info.get('RED'),   #0x767676,
    selected_fill=0x1A1A1A,
    selected_outline=0x2E2E2E,
    selected_label=0x525252,
)
buttons.append(button_view2)  # adding this button to the buttons group

button_view3 = Button(
    x=TAB_BUTTON_WIDTH * 2,  # Start after width of 2 buttons
    y=10,
    width=TAB_BUTTON_WIDTH,
    height=TAB_BUTTON_HEIGHT,
    label="For Yellow",
    style=Button.SHADOWROUNDRECT,
    label_font=font,
    label_color=0xFF7E00,
    fill_color=0x5C5B5C,
    outline_color=color_info.get('BLUE'), #0x767676,
    selected_fill=0x1A1A1A,
    selected_outline=0x2E2E2E,
    selected_label=0x525252,
)
buttons.append(button_view3)  # adding this button to the buttons group


button_view4 = Button(
    x=0,  # Start after width of 2 buttons
    y=75,
    width=TAB_BUTTON_WIDTH,
    height=TAB_BUTTON_HEIGHT,
    label="For Purple",
    style=Button.SHADOWROUNDRECT,
    label_font=font,
    label_color=0xFF7E00,
    fill_color=0x5C5B5C,
    outline_color=color_info.get('GREEN'),   #0x767676,,
    selected_fill=0x1A1A1A,
    selected_outline=0x2E2E2E,
    selected_label=0x525252,
)
buttons.append(button_view4)  # adding this button to the buttons group


button_view5 = Button(
    x=TAB_BUTTON_WIDTH * 1,  # Start after width of 2 buttons
    y=75,
    width=TAB_BUTTON_WIDTH,
    height=TAB_BUTTON_HEIGHT,
    label="For white",
    style=Button.SHADOWROUNDRECT,
    label_font=font,
    label_color=0xFF7E00,
    fill_color=0x5C5B5C,
    outline_color=color_info.get('RED'),   #0x767676,,
    selected_fill=0x1A1A1A,
    selected_outline=0x2E2E2E,
    selected_label=0x525252,
)
buttons.append(button_view5)  # adding this button to the buttons group


button_view6 = Button(
    x=TAB_BUTTON_WIDTH * 2,  # Start after width of 2 buttons
    y=75,
    width=TAB_BUTTON_WIDTH,
    height=TAB_BUTTON_HEIGHT,
    label="For Red",
    style=Button.SHADOWROUNDRECT,
    label_font=font,
    label_color=0xFF7E00,
    fill_color=0x5C5B5C,
    outline_color=color_info.get('BLACK'),   #0x767676,6,
    selected_fill=0x1A1A1A,
    selected_outline=0x2E2E2E,
    selected_label=0x525252,
)
buttons.append(button_view6)  # adding this button to the buttons group

# ======================= Add all of the main buttons to the splash Group ==========
for b in buttons:
    splash.append(b)

# =================== create a text label ==================
myTextLabel = Label(font, text="My text label", color=color_info.get('BLACK'))
myTextLabel.x = 110
myTextLabel.y = 60
splash.append(myTextLabel)

# === Label for sensor data ==================
sensorLabel = Label(font, text="My sensor label", color=color_info.get('BLACK'))
sensorLabel.x = 85
sensorLabel.y = 205
splash.append(sensorLabel)



display.root_group = splash # should this be here or later

colorIndex = 0


# ====== initialize =====
for b in buttons:       # set button select to off/False to start
    if b.selected == True:
        b.selected = False
        b.label = "off"

# there are 6 buttons, each place in the binary word maps to one button
button_selection = 0b000000


# ========== the application loop ==============
while True:
    #set_backlight(.5)
    my_light, my_temp = sensor_data()

    if my_light < 2000:
        set_backlight(.8)
    else:
        set_backlight(.2)

    Strsensor = (f"lum: {my_light} temp: {my_temp:.2f}")
    #Strsensor = "lum: {} temp: {}".format(my_light, my_temp)
    sensorLabel.text = Strsensor


    p = ts.touch_point
    selected_state(button_selection)
    # button items: https://docs.circuitpython.org/projects/display-button/en/latest/examples.html
    if p:
        for i, b in enumerate(buttons):
            #print("enumerate{} ".format(i))
            if b.contains(p):
                print("button {} pressed".format(i))
                if i == 0:                                  # === blue button
                    #print("000button{} pressed".format(i))
                    if b.selected == True:
                        print("Btn 1 is true")
                        pass
                    #b.label = "blue selected"
                    b.selected = True
                    button_selection = 0b000000
                    button_selection |= (1 << i)    #set to 1
                    bit_position = 1
                    #print(f"bitset: {button_selection}")
                    myTextLabel.text="Blue selected"
                    pixel.fill(color_info.get("BLUE")) # ====color_info.get('BLACK')
                    # for debounce
                    while ts.touch_point:
                        pass
                if i == 1:                                      # === green button
                    #print("111button{} pressed".format(i))
                    if b.selected == True:
                        print("Btn 2 is true")
                        pass
                    #buttons[1].label = "hello111"
                    #b.label = "green selected"
                    buttons[1].selected = True
                    button_selection = 0b000000
                    button_selection |= (1 << i)    #set to 2
                    bit_position = 2
                    #print(f"bitset: {button_selection}")
                    myTextLabel.text="Green selected"
                    pixel.fill(color_info.get("GREEN"))
                    # for debounce
                    while ts.touch_point:
                        pass
                if i == 2:                                      # === yellow button
                    #buttons[2].label = "yellow selected"
                    #print("222button{} pressed".format(i))
                    b.selected = True
                    button_selection = 0b000000
                    button_selection |= (1 << i)    #set to 4
                    bit_position = 3
                    #print(f"bitset: {button_selection}")
                    myTextLabel.text="Yellow selected"
                    pixel.fill(color_info.get("YELLOW"))
                    # for debounce
                    while ts.touch_point:
                        pass
                if i == 3:                                      # === purple button
                    #print("333button{} pressed".format(i))
                    b.selected = True
                    button_selection = 0b000000
                    button_selection |= (1 << i)    #set to 8
                    #print(f"bitset: {button_selection}")
                    bit_position = 4
                    myTextLabel.text="Purple selected"
                    pixel.fill(color_info.get("PURPLE"))
                    while ts.touch_point:
                        pass
                if i == 4:                                          # === white button
                    #print("444button{} pressed".format(i))
                    b.selected = True
                    button_selection = 0b000000
                    button_selection |= (1 << i)    #set to 16
                    #print(f"bitset: {button_selection}")
                    bit_position = 5
                    myTextLabel.text="White selected"
                    pixel.fill(color_info.get("WHITE"))
                    while ts.touch_point:
                        pass
                if i == 5:                                      # === red button
                    #print("555button{} pressed".format(i))
                    b.selected = True
                    button_selection = 0b000000
                    button_selection |= (1 << i)    #se to 32
                    bit_position = 6
                    #print(f"bitset: {button_selection}")
                    myTextLabel.text="Red selected"
                    pixel.fill(color_info.get("RED"))
                    while ts.touch_point:
                        pass
        while ts.touch_point:
            pass
        colorIndex += 1
        #print(f"dict len: {len(color_info)}")
        if colorIndex > (len(color_info)-1):
            colorIndex = 0
    pass