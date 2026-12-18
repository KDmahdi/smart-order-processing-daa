class HuffmanNode:
    def __init__(self, freq, char=None, left=None, right=None):
        self.freq = freq
        self.char = char
        self.left = left
        self.right = right


def _min_heap_push(heap, item):
    heap.append(item)
    i = len(heap) - 1
    while i > 0:
        parent = (i - 1) // 2
        if (heap[i][0], heap[i][1]) < (heap[parent][0], heap[parent][1]):
            heap[i], heap[parent] = heap[parent], heap[i]
            i = parent
        else:
            break


def _min_heap_pop(heap):
    top = heap[0]
    last = heap.pop()
    if heap:
        heap[0] = last
        i = 0
        n = len(heap)
        while True:
            left = 2 * i + 1
            right = 2 * i + 2
            smallest = i
            if left < n and (heap[left][0], heap[left][1]) < (heap[smallest][0], heap[smallest][1]):
                smallest = left
            if right < n and (heap[right][0], heap[right][1]) < (heap[smallest][0], heap[smallest][1]):
                smallest = right
            if smallest == i:
                break
            heap[i], heap[smallest] = heap[smallest], heap[i]
            i = smallest
    return top


def count_frequencies(text):
    freqs = {}
    for ch in text:
        freqs[ch] = freqs.get(ch, 0) + 1
    return freqs


def build_huffman_tree(freqs):
    if not freqs:
        return None
    heap = []
    uid = 0
    for ch, freq in freqs.items():
        _min_heap_push(heap, (freq, uid, HuffmanNode(freq, ch)))
        uid += 1

    while len(heap) > 1:
        f1, _, left = _min_heap_pop(heap)
        f2, _, right = _min_heap_pop(heap)
        _min_heap_push(heap, (f1 + f2, uid, HuffmanNode(f1 + f2, None, left, right)))
        uid += 1

    return heap[0][2]


def build_codes(root):
    codes = {}
    if root is None:
        return codes

    def walk(node, prefix):
        if node.char is not None:
            codes[node.char] = prefix if prefix else "0"
            return
        walk(node.left, prefix + "0")
        walk(node.right, prefix + "1")

    walk(root, "")
    return codes


def _serialize_tree(node, out):
    if node.char is not None:
        raw = node.char.encode("utf-8")
        out.append(1)
        out.append(len(raw))
        out.extend(raw)
        return
    out.append(0)
    _serialize_tree(node.left, out)
    _serialize_tree(node.right, out)


def _deserialize_tree(data, pos):
    flag = data[pos]
    pos += 1
    if flag == 1:
        length = data[pos]
        pos += 1
        ch = data[pos:pos + length].decode("utf-8")
        return HuffmanNode(0, ch), pos + length
    left, pos = _deserialize_tree(data, pos)
    right, pos = _deserialize_tree(data, pos)
    return HuffmanNode(0, None, left, right), pos


def _pack_bits(bit_str):
    padding = (8 - len(bit_str) % 8) % 8
    if padding:
        bit_str += "0" * padding
    out = bytearray()
    for i in range(0, len(bit_str), 8):
        out.append(int(bit_str[i:i + 8], 2))
    return bytes(out), padding


def huffman_encode(text):
    if not text:
        return {
            "blob": b"",
            "freqs": {},
            "codes": {},
            "original_bytes": 0,
            "encoded_bits": 0,
            "payload_bytes": 0,
            "overhead_bytes": 0,
            "total_bytes": 0,
            "reduction_no_overhead": 0.0,
            "reduction_with_overhead": 0.0,
        }

    freqs = count_frequencies(text)
    root = build_huffman_tree(freqs)
    codes = build_codes(root)

    bit_str = "".join(codes[ch] for ch in text)
    payload, padding = _pack_bits(bit_str)

    tree_bytes = bytearray()
    _serialize_tree(root, tree_bytes)

    blob = bytes([padding]) + bytes(tree_bytes) + payload
    original_bytes = len(text.encode("utf-8"))
    overhead_bytes = 1 + len(tree_bytes)
    payload_bytes = len(payload)
    total_bytes = len(blob)

    reduction_no_overhead = (1 - len(bit_str) / (original_bytes * 8)) * 100
    reduction_with_overhead = (1 - total_bytes / original_bytes) * 100

    return {
        "blob": blob,
        "freqs": freqs,
        "codes": codes,
        "original_bytes": original_bytes,
        "encoded_bits": len(bit_str),
        "payload_bytes": payload_bytes,
        "overhead_bytes": overhead_bytes,
        "total_bytes": total_bytes,
        "reduction_no_overhead": reduction_no_overhead,
        "reduction_with_overhead": reduction_with_overhead,
    }


def huffman_decode(blob):
    if not blob:
        return ""
    padding = blob[0]
    root, pos = _deserialize_tree(blob, 1)
    payload = blob[pos:]
    total_bits = len(payload) * 8 - padding

    if root.char is not None:
        return root.char * total_bits

    res = []
    node = root
    bits_read = 0
    for byte in payload:
        for shift in range(7, -1, -1):
            if bits_read >= total_bits:
                return "".join(res)
            bit = (byte >> shift) & 1
            node = node.right if bit else node.left
            if node.char is not None:
                res.append(node.char)
                node = root
            bits_read += 1
    return "".join(res)


def save_compressed(blob, path):
    with open(path, "wb") as f:
        f.write(blob)


def load_compressed(path):
    with open(path, "rb") as f:
        return f.read()