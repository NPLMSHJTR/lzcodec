#!/usr/bin/env node
/**
 * lzcodec: LZ77 with a 32 KB window and a hash chain of 3-byte prefixes.
 *
 * Token format (after the "LZ1" magic and the original length):
 *   0x00 <byte>                      literal
 *   0x01 <varint len-4> <varint dist> match
 *
 * There is no entropy stage. gzip pairs LZ77 with Huffman coding, so this codec
 * loses on ratio and the README says so; what it demonstrates is the dictionary
 * search and the round-trip.
 */

import { readFileSync, writeFileSync } from "node:fs";

const MAGIC = Buffer.from("LZ1", "ascii");
const WINDOW = 32768;
const MIN_MATCH = 4;
const MAX_MATCH = 258;
const HASH_BITS = 16;
const MAX_CHAIN = 64;

function writeVarint(target: number[], value: number): void {
  let remaining = value;
  while (remaining >= 0x80) {
    target.push((remaining & 0x7f) | 0x80);
    remaining = Math.floor(remaining / 128);
  }
  target.push(remaining);
}

function readVarint(data: Buffer, cursor: { position: number }): number {
  let result = 0;
  let scale = 1;
  while (true) {
    const byte = data[cursor.position++];
    result += (byte & 0x7f) * scale;
    if ((byte & 0x80) === 0) return result;
    scale *= 128;
  }
}

function hash3(data: Buffer, position: number): number {
  const value =
    (data[position] << 16) | (data[position + 1] << 8) | data[position + 2];
  return ((value * 2654435761) >>> (32 - HASH_BITS)) & ((1 << HASH_BITS) - 1);
}

export function compress(input: Buffer): Buffer {
  const output: number[] = [...MAGIC];
  writeVarint(output, input.length);

  const head = new Int32Array(1 << HASH_BITS).fill(-1);
  const previous = new Int32Array(input.length).fill(-1);

  const insert = (position: number): void => {
    if (position + 2 >= input.length) return;
    const slot = hash3(input, position);
    previous[position] = head[slot];
    head[slot] = position;
  };

  let position = 0;
  while (position < input.length) {
    let bestLength = 0;
    let bestDistance = 0;

    if (position + MIN_MATCH <= input.length) {
      let candidate = head[hash3(input, position)];
      let steps = 0;
      const limit = Math.min(MAX_MATCH, input.length - position);
      while (candidate >= 0 && steps < MAX_CHAIN) {
        const distance = position - candidate;
        if (distance > WINDOW) break;
        let length = 0;
        while (length < limit && input[candidate + length] === input[position + length]) {
          length += 1;
        }
        if (length > bestLength) {
          bestLength = length;
          bestDistance = distance;
          if (length === limit) break;
        }
        candidate = previous[candidate];
        steps += 1;
      }
    }

    if (bestLength >= MIN_MATCH) {
      output.push(0x01);
      writeVarint(output, bestLength - MIN_MATCH);
      writeVarint(output, bestDistance - 1);
      for (let offset = 0; offset < bestLength; offset++) insert(position + offset);
      position += bestLength;
    } else {
      output.push(0x00, input[position]);
      insert(position);
      position += 1;
    }
  }
  return Buffer.from(output);
}

export function decompress(data: Buffer): Buffer {
  if (!data.subarray(0, 3).equals(MAGIC)) throw new Error("not an lzcodec stream");
  const cursor = { position: 3 };
  const size = readVarint(data, cursor);
  const output = Buffer.alloc(size);
  let written = 0;
  while (written < size) {
    const tag = data[cursor.position++];
    if (tag === 0x00) {
      output[written++] = data[cursor.position++];
    } else if (tag === 0x01) {
      const length = readVarint(data, cursor) + MIN_MATCH;
      const distance = readVarint(data, cursor) + 1;
      if (distance > written) throw new Error("distance before start of stream");
      for (let offset = 0; offset < length; offset++) {
        output[written] = output[written - distance];
        written += 1;
      }
    } else {
      throw new Error(`unknown token 0x${tag.toString(16)} at ${cursor.position - 1}`);
    }
  }
  return output;
}

function main(): number {
  const [command, ...rest] = process.argv.slice(2);
  const args: Record<string, string> = {};
  for (let index = 0; index < rest.length; index++) {
    if (rest[index].startsWith("--")) args[rest[index].slice(2)] = rest[++index];
  }
  if (command === "compress") {
    const input = readFileSync(args.input);
    const started = process.hrtime.bigint();
    const packed = compress(input);
    const ms = Number(process.hrtime.bigint() - started) / 1e6;
    writeFileSync(args.out, packed);
    console.log(
      `compress: ${input.length} -> ${packed.length} bytes ` +
        `(${((packed.length / Math.max(1, input.length)) * 100).toFixed(1)}%, ${ms.toFixed(1)} ms)`,
    );
    return 0;
  }
  if (command === "decompress") {
    const packed = readFileSync(args.input);
    const started = process.hrtime.bigint();
    const output = decompress(packed);
    const ms = Number(process.hrtime.bigint() - started) / 1e6;
    writeFileSync(args.out, output);
    console.log(`decompress: ${output.length} bytes in ${ms.toFixed(1)} ms`);
    return 0;
  }
  console.error("usage: lz.ts compress|decompress --input f --out f");
  return 2;
}

process.exit(main());
