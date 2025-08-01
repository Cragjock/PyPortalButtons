# SPDX-FileCopyrightText: 2019 Limor Fried for Adafruit Industries
#
# SPDX-License-Identifier: MIT

import time
import board
import busio
import adafruit_adt7410
import adafruit_datetime
import json
import displayio
from adafruit_display_text.label import Label
from adafruit_bitmap_font import bitmap_font
import gc


#import wifi    # NG for this board per wifi API documentation
import supervisor
#import board
#import os

#print(wifi.radio.ipv4_address)

supervisor.runtime.autoreload = False   # from forum suggeation False stops it
# https://docs.circuitpython.org/en/latest/shared-bindings/supervisor/index.html#supervisor.Runtime
# https://github.com/todbot/circuitpython-tricks/blob/main/README.md#show-microcontrollerpin-to-board-mappings
#print(f"Free memory: {gc.mem_free()}" )
#print(f" board id: {board.board_id}" )
#print(f"board name: {os.uname().machine}")

cwd = ("/"+__file__).rsplit('/', 1)[0] # the current working directory (where this file is)

small_font = cwd+"/fonts/Arial-12.bdf"
medium_font = cwd+"/fonts/Arial-16.bdf"
large_font = cwd+"/fonts/Arial-Bold-24.bdf"
arrow_font = cwd+"/fonts/Arial-ItalicMT-17.bdf"

class OpenWeather_Graphics(displayio.Group):
    def __init__(self, root_group, *, am_pm=True, celsius=True):
        super().__init__()
        self.am_pm = am_pm
        self.celsius = celsius

        root_group.append(self)
        self._icon_group = displayio.Group()
        self.append(self._icon_group)
        self._text_group = displayio.Group()
        self.append(self._text_group)

        self._icon_sprite = None
        self._icon_file = None
        self.set_icon(cwd+"/weather_background.bmp")
        #self.set_icon(cwd+"/map.bmp")

        self.small_font = bitmap_font.load_font(small_font)
        self.medium_font = bitmap_font.load_font(medium_font)
        self.large_font = bitmap_font.load_font(large_font)
        self.arrow_font =  bitmap_font.load_font(arrow_font)

        gc.collect()

        glyphs = b'0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ-,.: '

        print("LOAD GLYPH")

        self.small_font.load_glyphs(glyphs)
        self.medium_font.load_glyphs(glyphs)
        self.large_font.load_glyphs(glyphs)
        self.arrow_font.load_glyphs(glyphs)
        self.large_font.load_glyphs(('°',))  # a non-ascii character we need for sure,works if commented out??? !
        self.arrow_font.load_glyphs(('↓',))  # a non-ascii character we need for sure U+2193
        self.arrow_font.load_glyphs(('↑',))  # a non-ascii character we need for sure U+2191

        print("END LOAD GLYPH")

        gc.collect()

        self.city_text = None

    # =========== TIME set-up
        self.time_text = Label(self.medium_font)
        self.time_text.x = 200
        self.time_text.y = 12
        self.time_text.color = 0xFFFFFF
        self._text_group.append(self.time_text)

    # =========== TEMPERATURE set-up
        self.temp_text = Label(self.large_font)
        self.temp_text.x = 200
        self.temp_text.y = 195
        self.temp_text.color = 0xFFFFFF
        self._text_group.append(self.temp_text)

    # =========== LARGE FONT wx description set-up
        self.main_text = Label(self.large_font) #large wx description
        self.main_text.x = 10
        self.main_text.y = 195
        self.main_text.color = 0xFFFFFF
        self._text_group.append(self.main_text)

    # =========== SMALL FONT wx description set-up
        self.description_text = Label(self.small_font) #small wx description
        self.description_text.x = 10
        self.description_text.y = 225
        self.description_text.color = 0xFFFFFF
        self._text_group.append(self.description_text)

    # =========== LONGITUDE set-up
        self.city_lon = Label(self.medium_font)
        self.city_lon.x = 175
        self.city_lon.y = 40
        self.city_lon.color = 0x00ff00 #0xFFFFFF
        self._text_group.append(self.city_lon)

    # =========== LATITUDE set-up
        self.city_lat = Label(self.medium_font)
        self.city_lat.x = 10
        self.city_lat.y = 40
        self.city_lat.color =  0x00ff00 #0xFFFFFF now green
        self._text_group.append(self.city_lat)

    # =========== WIND speed/direction set-up
        self.wx_wind = Label(self.small_font)
        self.wx_wind.x = 130
        self.wx_wind.y = 225
        self.wx_wind.color = 0xf0ff33 #0xFFFFFF =white, no set to yellow
        self._text_group.append(self.wx_wind)

    # =========== SUN rise set-up
        self.sun_data = Label(self.arrow_font)
        self.sun_data.x = 10
        self.sun_data.y = 70
        self.sun_data.color = 0xFFFFFF #=white, no set to yellow 0xf0ff33
        self._text_group.append(self.sun_data)


    # =========== SUN set set-up
        self.sunset_data = Label(self.arrow_font)
        self.sunset_data.x = 230
        self.sunset_data.y = 70
        self.sunset_data.color = 0xff0000 #0xFFFFFF =white, no set to blue 0x0000ff
        self._text_group.append(self.sunset_data)

   # ===== DATE set-up ======
        self.mydate = Label(self.small_font, color=0xFFFFFF)
        self.mydate.x = 130
        self.mydate.y = 55
        self._text_group.append(self.mydate)

    def display_weather(self, weather):
        try: # attempt to init. the temperature sensor
            i2c_bus = busio.I2C(board.SCL, board.SDA)
            adt = adafruit_adt7410.ADT7410(i2c_bus, address=0x48)
            adt.high_resolution = True
        except ValueError:
            adt = None
        print(f"adt temp: {adt.temperature}")

        weather = json.loads(weather)

        # set the icon/background
        weather_icon = weather['weather'][0]['icon']
        self.set_icon(cwd+"/icons/"+weather_icon+".bmp")
        #self.set_icon(cwd+"/icons/"+weather_icon+".png")

        city_name =  weather['name'] + ", " + weather['sys']['country']

        # ==== post LATITUDE
        my_latitude = weather['coord']['lat']
        text_my_latitude= str(my_latitude)
        lattest = text_my_latitude[:5]
        text_my_latitude =f"Lat: {lattest}"
        self.city_lat.text = text_my_latitude

        # ===== post LONGITUDE
        my_longitude = weather['coord']['lon']
        text_my_longitude= str(my_longitude)
        lontest = text_my_longitude[:7]
        text_my_longitude= f"Lon: {lontest}"
        self.city_lon.text = text_my_longitude # text.text = "arrows: ↥↥↥↥↥↥↥"
        #self.city_lon.text = "arrows: ↥↥↥↥↥↥↥"  ↑

        # ===== post WIND speed/direction
        the_wind_speed =weather['wind']['speed']
        the_wind_direction = weather['wind']['deg']
        text_wind = f"Wind {the_wind_speed} mph from {the_wind_direction}°"
        self.wx_wind.text= text_wind

        # ===== post SUNRISE
        TZ_ADJUST_SECONDS = 7*60*60 # PDT
        sunrise_data = weather['sys']['sunrise']    # get sunrise from json
        sunset_data = weather['sys']['sunset']      # get sunset from json

        local_sunrise_time = adafruit_datetime.datetime.fromtimestamp(sunrise_data - TZ_ADJUST_SECONDS)   # from unix to timestamp, adjust for UTC
        local_sunset_time = adafruit_datetime.datetime.fromtimestamp(sunset_data - TZ_ADJUST_SECONDS)           # from unix to timestamp

        #text_sun_data = f"Sun data {local_sunrise_time}↑↑"
        #self.sun_data.text= text_sun_data

        newstring_1 = str(local_sunrise_time)           # convert to string, adafruit lacks strftime() function
        newstring_2 = str(local_sunset_time)            # convert to string, adafruit lacks strftime() function

        newstring_rise = newstring_1.split()                 # split the 2025-07-17 20:01:48
        newstring_set = newstring_2.split()             # split the 2025-07-17 20:01:48

        print(f"newstring: {newstring_rise}")
        print(newstring_rise[0])                             # [0] contains 2025-07-17
        print(newstring_rise[1])                             # [1] contains 20:01:48

        usestring_rise = newstring_rise[1]
        print(usestring_rise)
        text_sun_data = f"Sun rise:\n{usestring_rise}↑↑"
        self.sun_data.text= text_sun_data               # post this string to the display

        usestring_set = newstring_set[1]
        print(usestring_set)
        text_sun_data = f"Sun set:\n{usestring_set}↓↓"
        self.sunset_data.text= text_sun_data               # post this string to the display
        self.sunset_data.text= text_sun_data            #"Sun Set↓↓"

        #print(f"rise time↑↑: {formatted_rise}")
        #print(f"set time↓↓: {formatted_set}")


       # ===== post DATE
        now = time.localtime()
        year=now[0]
        month=now[1]
        day=now[2]
        print(f"{month}-{day}-{year}")
        d_format_string = "%d-%d-%d"
        dtext = d_format_string % (month, day, year)
        self.mydate.text=dtext

        print(city_name)
        if not self.city_text:
            self.city_text = Label(self.medium_font, text=city_name)
            self.city_text.x = 10
            self.city_text.y = 12
            self.city_text.color = 0xFFFFFF
            self._text_group.append(self.city_text)

        self.update_time()

        main_text = weather['weather'][0]['main']
        print(main_text)
        self.main_text.text = main_text

        temperature = weather['main']['temp'] - 273.15 # its...in kelvin
        print(temperature)
        if self.celsius:
            self.temp_text.text = "%d °C" % temperature
        else:
            self.temp_text.text = "%d °F" % ((temperature * 9 / 5) + 32)

        description = weather['weather'][0]['description']
        description = description[0].upper() + description[1:]
        print(description)
        self.description_text.text = description
        # "thunderstorm with heavy drizzle"

    def update_time(self):
        """Fetch the time.localtime(), parse it out and update the display text"""
        now = time.localtime()
        #year=now[0]
        #month=now[1]
        #day=now[2]
        #print(f"{month}-{day}-{year}")
        hour = now[3]
        minute = now[4]
        format_str = "%d:%02d"
        if self.am_pm:
            if hour >= 12:
                hour -= 12
                format_str = format_str+" PM"
            else:
                format_str = format_str+" AM"
            if hour == 0:
                hour = 12
        time_str = format_str % (hour, minute)
        print(time_str)
        self.time_text.text = time_str
        #d_format_string = "%d-%d-%d"
        #dtext = d_format_string % (month, day, year)
        #label_Date = Label(self.small_font, text=dtext, color=0xFFFFFF)
        #label_Date.x = 130
        #label_Date.y = 55
        #self._text_group.append(label_Date)

    def set_icon(self, filename):
        """The background image to a bitmap file.

        :param filename: The filename of the chosen icon

        """
        print("Set icon to ", filename)
        if self._icon_group:
            self._icon_group.pop()

        if not filename:
            return  # we're done, no icon desired

        icon = displayio.OnDiskBitmap(filename)
        self._icon_sprite = displayio.TileGrid(icon, pixel_shader=icon.pixel_shader)

        self._icon_group.append(self._icon_sprite)