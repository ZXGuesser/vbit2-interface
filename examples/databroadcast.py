#!/usr/bin/env python3

'''
Script demonstrating the insertion of multiple data broadcast streams.

VBIT2 is generally very efficient with line utilisation and so generates
very few filler packets which can be substituted for data broadcast packets
on any reasonably full service.
Therefore it will likely be necessary to assign a dedicated data broadcast line
in vbit.conf with datacast_lines=1 to guarantee sufficient bandwidth for this
example.

Address and port number can be specified as command line arguments.
Defaults to port 1992 on localhost.
'''

from vbit2interface import interface

import threading
import time
import sys

if len(sys.argv) > 1:
    host = sys.argv[1]
else:
    host = "localhost"

if len(sys.argv) > 2:
    port = int(sys.argv[2])
else:
    port = 1992

def sendMessage(c, channel, ial, spa, ci, message, explicitCI=False, useDL=False):
    data = message.replace('\n', '\r\n').encode('ascii','ignore')
    pos = 0
    
    while pos < len(data) - 1:
        with lock:
            c.setChannel(channel)
            res = c.datacastFormatA(data[pos:pos+37], ial, spa, ci, explicitCI=explicitCI, useDL=useDL)
        if res == 0:
            time.sleep(0.02)
        else:
            ci = (ci + 1) & 0xFF
            pos += res
        time.sleep(0.04) # give decoder 2 fields to process every line we send
    
    return ci

def thread1(c):
    # this thread transmits a message on data channel 11 with no SPA listing the available streams.
    ci = 0
    datachannel = 11
    ial = 0 # SPA has 0 digits
    spa = 0
    try:
        while True:
            ci = sendMessage(c,datachannel,ial,spa,ci,"\x1eAvailable datacast streams\n\n DC:   SPA:    Description:\n 11    1       Test stream 1\n 11    0123    Test stream 2\n 08    FF      Test stream 3\n\n")
            time.sleep(2)
    except:
        sys.exit()

def thread2(c):
    # this thread transmits a test message on data channel 11, SPA 0x1.
    ci = 0
    datachannel = 11
    ial = 1 # SPA has 1 digit
    spa = 0x1
    try:
        while True:
            ci = sendMessage(c,datachannel,ial,spa,ci,"This is a test datacast stream on datachannel 11.\nIt has Service Packet Address 0x1 and a Data Length byte.\n\n", useDL=True)
            time.sleep(1)
            ci = sendMessage(c,datachannel,ial,spa,ci,"This test is originated by a multithreaded python script which submits datacast\npacket streams to the new datacast API of vbit2.\n\n", useDL=True)
            time.sleep(3)
    except:
        sys.exit()

def thread3(c):
    # this thread transmits a test message on data channel 11, SPA 0x0123.
    ci = 0
    datachannel = 11
    ial = 4 # SPA has 4 digits
    spa = 0x0123
    try:
        while True:
            ci = sendMessage(c,datachannel,ial,spa,ci,"\rThis is a test datacast stream on datachannel 11.\nIt has Service Packet Address 0x0123 and an explicit continuity indicator byte.\n\n", explicitCI=True)
            time.sleep(1)
            ci = sendMessage(c,datachannel,ial,spa,ci,"\rThis test is originated by a multithreaded python script which submits datacast\npacket streams to the new datacast API of vbit2.\n\n", explicitCI=True)
            time.sleep(3)
    except:
        sys.exit()

def thread4(c):
    # this thread transmits a test message on data channel 8, SPA 0xFF.
    ci = 0
    datachannel = 8
    ial = 2 # SPA has 2 digits
    spa = 0xffffff # only lower 8 bits of value used is sent as IAL is 2
    try:
        while True:
            ci = sendMessage(c,datachannel,ial,spa,ci,"\rThis is a test datacast stream on datachannel 8.\nIt has Service Packet Address 0xff\n\n")
            time.sleep(1)
            ci = sendMessage(c,datachannel,ial,spa,ci,"\rThis test is originated by a multithreaded python script which submits datacast\npacket streams to the new datacast API of vbit2.\n\n")
            time.sleep(3)
    except:
        sys.exit()

lock = threading.Lock()

c = interface.Client(host,port) # Connect to VBIT2 instance

# start threads
t1 = threading.Thread(target=thread1, args=(c,))
t1.daemon = True
t1.start()
t2 = threading.Thread(target=thread2, args=(c,))
t2.daemon = True
t2.start()
t3 = threading.Thread(target=thread3, args=(c,))
t3.daemon = True
t3.start()
t4 = threading.Thread(target=thread4, args=(c,))
t4.daemon = True
t4.start()
time.sleep(1)

while len(threading.enumerate()) == 5:
    time.sleep(5) # check threads are alive every 5 seconds