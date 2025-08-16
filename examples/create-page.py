#!/usr/bin/env python3

'''
Script demonstrating the creation of a single teletext page containing both
hard-coded and dynamically generated content.

Address and port number can be specified as command line arguments.
Defaults to port 1992 on localhost.
'''

from vbit2interface import interface

import sys

import datetime

if len(sys.argv) > 1:
    host = sys.argv[1]
else:
    host = "localhost"

if len(sys.argv) > 2:
    port = int(sys.argv[2])
else:
    port = 1992

c = interface.Client(host, port) # Connect to VBIT2 instance

c.setChannel(0) # Select interface channel 0 (for accessing the PAGESAPI)

c.deletePage(0x101) # delete existing page 101 if present in service

c.openPage(0x101) # Open page 101 for editing (creates new page)
c.setSubPage(0x0000) # Create new blank subpage
c.setSubPageOptions(erase=True)

# add some row data
c.setRow(1, "\x06New page created by createPage.py      ".encode(encoding='ascii'));

now = datetime.datetime.now()
line = ("\x03At " + now.strftime('%H:%M:%S') + " on " + now.date().isoformat()).ljust(40)
c.setRow(3, line.encode(encoding='ascii'));

# Add fastext labels and link data
c.setRow(24, "\x01Other stuff\x02Sausages\x03Biscuits\x06Cabbages ".encode(encoding='ascii'));
c.setFastext([0x150,0x200,0x201,0x203,0x8ff,0x100])

c.close()
