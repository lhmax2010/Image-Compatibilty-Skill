#!/usr/bin/env python3
"""Construct a tiny synthetic ELF as bytes; do not execute it."""
import argparse
from pathlib import Path
import struct


def arm_isa_fixture():
    data=bytearray(640)
    data[:16]=b'\x7fELF'+bytes((1,1,1,0))+bytes(8)
    # ELF32 ARM EABI5, ET_EXEC, one RX LOAD, and a genuine two-row dynsym.
    struct.pack_into('<HHIIIIIHHHHHH',data,16,2,40,1,0x1080,52,320,0x05000000,52,32,1,40,5,4)
    struct.pack_into('<IIIIIIII',data,52,1,0,0x1000,0x1000,len(data),len(data),5,4096)
    struct.pack_into('<I',data,128,0xe710f110)  # ARM SDIV; never executed.
    strings=b'\0fixture_isa\0';data[192:192+len(strings)]=strings
    names=b'\0.text\0.dynsym\0.dynstr\0.shstrtab\0';data[224:224+len(names)]=names
    struct.pack_into('<IIIBBH',data,176,1,0x1080,4,0x12,0,1)
    sections=((1,1,6,0x1080,128,4,0,0,4,0),
              (7,11,2,0x10a0,160,32,3,1,4,16),
              (15,3,2,0x10c0,192,len(strings),0,0,1,0),
              (23,3,0,0,224,len(names),0,0,1,0))
    for index,row in enumerate(sections,1):struct.pack_into('<IIIIIIIIII',data,320+40*index,*row)
    return bytes(data)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('output',type=Path)
    args=parser.parse_args()
    with args.output.open('xb') as stream:stream.write(arm_isa_fixture())
