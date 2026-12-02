"""Frozen SF19 P_hm forward pass to fit the 128 output weights of each layer stack."""
import io
import struct

import chess
import numpy as np


def packed(stream, shape):
    if stream.read(17) != b"COMPRESSED_LEB128":
        raise ValueError("Expected the frozen P_hm compressed tensor")
    size, = struct.unpack("<I", stream.read(4))
    values = []
    word = shift = 0
    for byte in stream.read(size):
        word |= (byte & 127) << shift
        shift += 7
        if not byte & 128:
            values.append(word - (1 << shift) if byte & 64 else word)
            word = shift = 0
    if shift:
        raise ValueError("Incomplete signed LEB128 value")
    return np.asarray(values, dtype=np.int32).reshape(shape)


def array(stream, dtype, shape):
    dt = np.dtype(dtype)
    return np.frombuffer(stream.read(dt.itemsize * int(np.prod(shape))), dtype=dt).reshape(shape).astype(np.int32)


def trunc_div(n, d):
    return (1 if n >= 0 else -1) * (abs(n) // d)


def activation(x, shift):
    squared = np.minimum(127, x.astype(np.int64)**2 >> (2 * shift + 7))
    return np.concatenate((squared, np.clip(x >> shift, 0, 127))).astype(np.int32)


def cp_per_unit(board):
    counts = [len(board.pieces(p, c)) for p in chess.PIECE_TYPES for c in chess.COLORS]
    material = sum(n * weight for n, weight in zip(counts, (1,1,3,3,3,3,5,5,9,9,0,0)))
    m = min(78, max(17, material)) / 58
    return 100 / (((-142.72052667*m + 372.35176398)*m - 340.71073572)*m + 415.23490212)


class SmallNet:
    def __init__(self, data):
        self.data = data
        stream = io.BytesIO(data)
        version, architecture, description = struct.unpack("<III", stream.read(12))
        stream.seek(description, 1)
        feature_hash, = struct.unpack("<I", stream.read(4))
        if (version, architecture, feature_hash) != (0x6A448AFA, 0x0C1035AE, 0x6F2344B8):
            raise ValueError("Expected frozen SF19 P_hm format")
        self.ft_bias = packed(stream, (1024,))
        self.ft = packed(stream, (768, 1024))
        self.psqt = packed(stream, (768, 8))
        self.stacks, self.offsets = [], []
        for _ in range(8):
            stack_hash, = struct.unpack("<I", stream.read(4))
            if stack_hash != architecture ^ feature_hash:
                raise ValueError("Unexpected layer stack")
            layers = []
            for outputs, inputs in ((32, 1024), (32, 64), (1, 128)):
                bias = array(stream, "<i4", (outputs,))
                if outputs == 1:
                    self.offsets.append(stream.tell())
                layers.append((bias, array(stream, "i1", (outputs, inputs))))
            self.stacks.append(layers)
        if stream.read(1):
            raise ValueError("Trailing network data")

    def features(self, board):
        pieces = board.piece_map()
        bucket = (len(pieces) - 1) // 4
        inputs, psqt = [], []
        for side in (board.turn, not board.turn):
            mirror = (7 if chess.square_file(board.king(side)) < 4 else 0) ^ (0 if side else 56)
            idx = [(sq ^ mirror) + 64 * (p.piece_type - 1 + 6 * (p.color != side))
                   for sq, p in pieces.items()]
            acc = np.clip(self.ft_bias + self.ft[idx].sum(axis=0), 0, 255)
            inputs.append(acc[:512] * acc[512:] // 512)
            psqt.append(int(self.psqt[idx, bucket].sum()))
        (b0, w0), (b1, w1), (b2, w2) = self.stacks[bucket]
        x = w0 @ np.concatenate(inputs) + b0
        first = activation(x, 7)
        hidden = np.concatenate((first, activation(w1 @ first + b1, 6)))
        final = int((w2 @ hidden + b2)[0]) + int(x[-2] - x[-1])
        raw = trunc_div(psqt[0] - psqt[1], 32) + trunc_div(final * 600, 16384)
        return bucket, hidden, raw

    def export(self, delta):
        data = bytearray(self.data)
        for b, offset in enumerate(self.offsets):
            old = self.stacks[b][-1][1][0]
            data[offset:offset+128] = np.clip(np.rint(old + delta[b]), -128, 127).astype("i1").tobytes()
        return bytes(data)
