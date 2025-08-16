#!/usr/bin/env python3

'''
Script demonstrating the modification of the header templates to implement an
obnoxious scrolling advert effect as seen on some commercial teletext services.

Address and port number can be specified as command line arguments.
Defaults to port 1992 on localhost.
'''

from vbit2interface import interface

import time
import atexit
import sys

if len(sys.argv) > 1:
    host = sys.argv[1]
else:
    host = "localhost"

if len(sys.argv) > 2:
    port = int(sys.argv[2])
else:
    port = 1992

c = interface.Client(host, port) # Connect to VBIT2 instance

c.setChannel(0) # Select interface channel 0 (for accessing the CONFIGAPI)

original = c.getHeaderTemplate() # read the existing page header template

def restore():
    c.setHeaderTemplate(original) # restore the original template
    c.close()

atexit.register(restore) # ensure template gets restored if script terminates

advert = (' '*8 + "Use the vbit2-interface Python module!" + ' '*8).encode(encoding='ascii')

for i in range(0, len(advert) - 7):
    c.setHeaderTemplate(original[0:24] + advert[i:i+8])
    time.sleep(0.2)
