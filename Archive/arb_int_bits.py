from math import ceil
import os
import struct

def encode_arbitrary_int_bits(*nums) -> tuple:
    '''
    Encodes a series of ints to a new int, also returning a tuple of bit lengths represented in the final int.
    This is used to potentially shrink numeric data for data transport.
    For instance, if we store the numbers 14 and 47 (1110, 101111) as shorts, we need 4 total bytes (00000000_00001110, 00000000_00101111).
    These numbers are small enough that they don't need all the available bits. If we combine the binary numbers, we can
    use 2 bytes to convery the same information (00000011_10101111), but we also need to know how many bits each number occupies
                                                       aa_aabbbbbb
    so it can later be decoded. For this reason, it is not beneficial for numbers smaller than 1 byte (128) or that are close to being
    just under a power of 2.
    -------------------------------------------------------------------------------------------------
    Actually this shit is never beneficial. Minimum 8 bits lost vs maximum 7 bits gained. I'm stupid.
    -------------------------------------------------------------------------------------------------
    '''
    assert nums[0]  # first value can't be 0
    bit_lengths = []
    input_byte_count = 0
    result_b2 = ''
    for _, num in enumerate(nums):
        bin_str = bin(num).replace('0b', '')
        result_b2 += bin_str
        input_byte_count += ceil(len(bin_str) / 8)
        bit_lengths.append(len(bin_str))
    print(nums, 'input bytes:', input_byte_count)
    print(result_b2)
    result_b10 = int(result_b2, 2)
    print(result_b10)
    output_byte_count = ceil(len(result_b2) / 8)
    for bl in bit_lengths:
        output_byte_count += ceil(len(bin(bl).replace('0b', '')) / 8)
    output = result_b10, tuple(bit_lengths)
    print(output, 'output bytes:', output_byte_count)
    return output

def decode_arbitrary_int_bits(result_b10: int, bit_lengths: tuple) -> tuple:
    nums = []
    print(result_b10)
    result_b2 = bin(result_b10).replace('0b', '')
    print(result_b2)
    for bl in bit_lengths:
        try:
            nums.append(int(result_b2[:bl], 2))
        except ValueError:
            break
        result_b2 = result_b2[bl:]
    return tuple(nums)

if __name__ == '__main__':
    a = encode_arbitrary_int_bits(2048, 2048, 2048, 2048, 2048, 2048, 2048, 2048, 2048, 2048, 2048)
    # print(a)
    b = decode_arbitrary_int_bits(*a)
    print(b)