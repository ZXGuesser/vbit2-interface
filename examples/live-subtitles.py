#!/usr/bin/env python3

'''
Script demonstrating the the use of one-shot pages to implement a crude live
subtitling terminal.

Takes text input from the console, and outputs formatted subtitles as one-shot
transmissions on page 888.
When no input is received for five seconds the page is switched back to normal
mode and a bug added to the top right of the screen.

Address and port number can be specified as command line arguments.
Defaults to port 1992 on localhost.
'''

from vbit2interface import interface

from textwrap import wrap
import time
import threading
import queue
import sys

if len(sys.argv) > 1:
    host = sys.argv[1]
else:
    host = "localhost"

if len(sys.argv) > 2:
    port = int(sys.argv[2])
else:
    port = 1992

def subtitle(c, t, col, strings, clear):
    # t is the time to keep subtitle on air
    # col is a teletext colour code
    # strings is a list of strings pre-wrapped to 36 characters wide
    # clear flag clears down page at end of subtitle
    now = time.time() # time subtitle relative to start of function
    c.openPage(0x888, oneShot=True)
    c.setSubPage(0x0000)
    c.deleteRow(1) # remove 888 bug
    c.setSubPageOptions(erase=True, newsflash=False, subtitle=True, suppressHeader=False,  update=False, interruptedSequence=False, inhibit=False, transmitPage=True, language=0, region=0, cycleTime=1, timedMode=False)
    
    row = 24 - (len(strings)*2) # calculate first row based on number of lines to display
    
    # ensure unused lines are clear
    if len(strings) < 3:
        c.deleteRow(18)
    if len(strings) < 2:
        c.deleteRow(20)
    
    for string in strings:
        line = bytearray([col, 0x0d, 0x0b, 0x0b]) + string.encode(encoding='ascii') + bytearray([0x0a, 0x0a]) # assemble subtitle with colour, double height, and boxing control codes
        if len(line) < 40:
            line = line + bytearray([0x20] * (40 - len(line))) # pad line with spaces
        c.setRow(row, line[0:40]);
        row = row+2
    c.closePage()
    
    print ("on:  ", time.time() - now)
    time.sleep((now - time.time()) + (t/2))
    # re-transmit page halfway through on air time
    c.openPage(0x888, oneShot=True)
    c.setSubPage(0x0000)
    c.setSubPageOptions(erase=False, newsflash=False, subtitle=True, suppressHeader=False,  update=False, interruptedSequence=False, inhibit=False, transmitPage=True, language=0, region=0, cycleTime=1, timedMode=False) # clear erase flag to prevent flicker on retransmission
    c.closePage()
    print ("re:  ", time.time() - now)
    time.sleep((now - time.time()) + t)
    if clear:
        # clear down page at end of subtitle
        c.openPage(0x888, oneShot=True)
        c.setSubPage(0x0000)
        c.setSubPageOptions(erase=True, newsflash=False, subtitle=True, suppressHeader=False,  update=False, interruptedSequence=False, inhibit=False, transmitPage=True, language=0, region=0, cycleTime=1, timedMode=False)
        c.deleteRow(18)
        c.deleteRow(20)
        c.deleteRow(22)
        c.closePage()
    print ("off: ", time.time() - now)
    return time.time() # return the current time

q = queue.Queue()

def worker():
    # interface worker thread
    c = interface.Client(host,port) # Connect to VBIT2 instance

    c.setChannel(0)
    
    c.deletePage(0x888) # remove any existing page 888
    c.openPage(0x888)
    c.setSubPage(0x0000)
    c.setSubPageOptions(erase=True, newsflash=False, subtitle=True, suppressHeader=False,  update=False, interruptedSequence=False, inhibit=False, transmitPage=True, language=0, region=0, cycleTime=1, timedMode=False) # erase any stuck page
    c.closePage()
    
    timeout = time.time()
    
    while True:
        try:
            string, clear = q.get_nowait() # retrieve subtitle and clear flag from queue
            timeout = subtitle(c, 2, 0x03, string, clear) + 5 # sent subtitle and move timeout 5 seconds after the off air time
            # all subtitles hard coded to yellow, and 2 seconds on air
        except queue.Empty:
            pass
        time.sleep(0.1)
        if timeout and time.time() > timeout:
            # clock has passed timeout
            try:
                # clear one-shot flag and add 888 bug
                c.openPage(0x888)
                c.setSubPage(0x0000)
                c.setSubPageOptions(erase=False, newsflash=False, subtitle=True, suppressHeader=False,  update=False, interruptedSequence=False, inhibit=False, transmitPage=True, language=0, region=0, cycleTime=1, timedMode=False)
                c.setRow(1, "\x04\x1d\x03                               \x0b\x0b888 ".encode(encoding='ascii'));
                
                c.closePage()
                timeout = 0
            except interface.ResourceBusyError:
                pass

threading1 = threading.Thread(target=worker)
threading1.daemon = True
threading1.start()

while True:
    string = input() # wait for user to input some text
    string = wrap(string, width=36) # wrap text to fit in a subtitle
    
    off = 0
    remaining = len(string)
    while remaining > 0:
        # limit subtitles to three lines high and scroll longer messages out as multiple subtitles
        q.put((string[off:off+3],remaining <= 3)) # list of strings and clear flag
        remaining = len(string) - off - 3
        off = off + 2
