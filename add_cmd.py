import serial
import struct
import time
from datetime import datetime

# =========================
# Serial Configuration
# =========================
try:
    ser = serial.Serial("COM4", 115200)
    print(f"✓ Serial port opened: {ser.port}\n")
except Exception as e:
    print(f"✗ Failed to open serial port: {e}")
    exit(1)

# =========================
# Protocol Constants
# =========================
MSG_REQ = 0
MSG_RESP = 1

MOD_SD = 0
MOD_FLASH = 1
MOD_PAYLOAD = 2

CMD_INIT_SD = 0
CMD_DEINIT_SD = 1

# ---------- TEST folder ----------
CMD_WRITE_SD_TEST = 21
CMD_READ_SD_TEST = 31
CMD_LIST_FILE_TEST = 41
CMD_DEL_FILE_TEST = 51
CMD_EDIT_FILE_TEST = 81

# ---------- OBC folder ----------
CMD_WRITE_SD_OBC = 22
CMD_READ_SD_OBC = 32
CMD_LIST_FILE_OBC = 42
CMD_DEL_FILE_OBC = 52
CMD_EDIT_FILE_OBC = 82

# ---------- PAYLOAD folder ----------
CMD_WRITE_SD_PAYLOAD = 23
CMD_READ_SD_PAYLOAD = 33
CMD_LIST_FILE_PAYLOAD = 43
CMD_DEL_FILE_PAYLOAD = 53
CMD_EDIT_FILE_PAYLOAD = 83

CMD_READ_CONFIG = 6
CMD_WRITE_CONFIG = 7

RESP_OK = 9
RESP_ERR = 1
RESP_CONTINUE = 2

HEADER_FORMAT = "<BBBHH"
HEADER_SIZE = struct.calcsize(HEADER_FORMAT)

CURRENT_CMD = None

# =========================
# Pretty Output Utilities
# =========================
WIDTH = 78

def hr(ch="—", w=WIDTH):
    return ch * w

def title(text):
    print("\n" + hr("="))
    print(text.center(WIDTH))
    print(hr("="))

def section(text):
    print("\n" + hr("-"))
    print(f"{text}")
    print(hr("-"))

def ts():
    return datetime.now().strftime("%H:%M:%S")

def fmt_bytes(n):
    if n < 1024:
        return f"{n} B"
    if n < 1024**2:
        return f"{n/1024:.2f} KB"
    if n < 1024**3:
        return f"{n/1024**2:.2f} MB"
    return f"{n/1024**3:.2f} GB"

def fmt_crc(x):
    return f"0x{x:08X}"

def badge(ok: bool, ok_text="OK", ng_text="FAIL"):
    return f"[{'✓' if ok else '✗'} {ok_text if ok else ng_text}]"

def kv(key, value, key_w=28):
    print(f"{key:<{key_w}} : {value}")

def row(cols, widths):
    out = []
    for c, w in zip(cols, widths):
        out.append(str(c)[:w].ljust(w))
    print("  " + " | ".join(out))

def table_header(cols, widths):
    row(cols, widths)
    print("  " + "-+-".join(["-" * w for w in widths]))

def progress_line(chunk_no, chunk_len, crc_stm, crc_pc, ok):
    row([
        f"{chunk_no:>4}",
        f"{chunk_len:>7}",
        fmt_crc(crc_stm),
        fmt_crc(crc_pc),
        "MATCH" if ok else "MISMATCH"
    ], [4, 7, 12, 12, 10])

def log_tx(cmd_id, seq_id, payload_len):
    print(f"{ts()}  TX  cmd={cmd_id:<2} seq={seq_id:<4} len={payload_len}")

def log_rx(cmd_id, seq_id, payload_len):
    print(f"{ts()}  RX  resp={cmd_id:<2} seq={seq_id:<4} len={payload_len}")

def set_current_cmd(cmd_id):
    global CURRENT_CMD
    CURRENT_CMD = cmd_id

# =========================
# CRC32 (MPEG2) Table
# =========================
CRC32_TABLE = [
    0x00000000, 0x04c11db7, 0x09823b6e, 0x0d4326d9,
    0x130476dc, 0x17c56b6b, 0x1a864db2, 0x1e475005,
    0x2608edb8, 0x22c9f00f, 0x2f8ad6d6, 0x2b4bcb61,
    0x350c9b64, 0x31cd86d3, 0x3c8ea00a, 0x384fbdbd,
    0x4c11db70, 0x48d0c6c7, 0x4593e01e, 0x4152fda9,
    0x5f15adac, 0x5bd4b01b, 0x569796c2, 0x52568b75,
    0x6a1936c8, 0x6ed82b7f, 0x639b0da6, 0x675a1011,
    0x791d4014, 0x7ddc5da3, 0x709f7b7a, 0x745e66cd,
    0x9823b6e0, 0x9ce2ab57, 0x91a18d8e, 0x95609039,
    0x8b27c03c, 0x8fe6dd8b, 0x82a5fb52, 0x8664e6e5,
    0xbe2b5b58, 0xbaea46ef, 0xb7a96036, 0xb3687d81,
    0xad2f2d84, 0xa9ee3033, 0xa4ad16ea, 0xa06c0b5d,
    0xd4326d90, 0xd0f37027, 0xddb056fe, 0xd9714b49,
    0xc7361b4c, 0xc3f706fb, 0xceb42022, 0xca753d95,
    0xf23a8028, 0xf6fb9d9f, 0xfbb8bb46, 0xff79a6f1,
    0xe13ef6f4, 0xe5ffeb43, 0xe8bccd9a, 0xec7dd02d,
    0x34867077, 0x30476dc0, 0x3d044b19, 0x39c556ae,
    0x278206ab, 0x23431b1c, 0x2e003dc5, 0x2ac12072,
    0x128e9dcf, 0x164f8078, 0x1b0ca6a1, 0x1fcdbb16,
    0x018aeb13, 0x054bf6a4, 0x0808d07d, 0x0cc9cdca,
    0x7897ab07, 0x7c56b6b0, 0x71159069, 0x75d48dde,
    0x6b93dddb, 0x6f52c06c, 0x6211e6b5, 0x66d0fb02,
    0x5e9f46bf, 0x5a5e5b08, 0x571d7dd1, 0x53dc6066,
    0x4d9b3063, 0x495a2dd4, 0x44190b0d, 0x40d816ba,
    0xaca5c697, 0xa864db20, 0xa527fdf9, 0xa1e6e04e,
    0xbfa1b04b, 0xbb60adfc, 0xb6238b25, 0xb2e29692,
    0x8aad2b2f, 0x8e6c3698, 0x832f1041, 0x87ee0df6,
    0x99a95df3, 0x9d684044, 0x902b669d, 0x94ea7b2a,
    0xe0b41de7, 0xe4750050, 0xe9362689, 0xedf73b3e,
    0xf3b06b3b, 0xf771768c, 0xfa325055, 0xfef34de2,
    0xc6bcf05f, 0xc27dede8, 0xcf3ecb31, 0xcbffd686,
    0xd5b88683, 0xd1799b34, 0xdc3abded, 0xd8fba05a,
    0x690ce0ee, 0x6dcdfd59, 0x608edb80, 0x644fc637,
    0x7a089632, 0x7ec98b85, 0x738aad5c, 0x774bb0eb,
    0x4f040d56, 0x4bc510e1, 0x46863638, 0x42472b8f,
    0x5c007b8a, 0x58c1663d, 0x558240e4, 0x51435d53,
    0x251d3b9e, 0x21dc2629, 0x2c9f00f0, 0x285e1d47,
    0x36194d42, 0x32d850f5, 0x3f9b762c, 0x3b5a6b9b,
    0x0315d626, 0x07d4cb91, 0x0a97ed48, 0x0e56f0ff,
    0x1011a0fa, 0x14d0bd4d, 0x19939b94, 0x1d528623,
    0xf12f560e, 0xf5ee4bb9, 0xf8ad6d60, 0xfc6c70d7,
    0xe22b20d2, 0xe6ea3d65, 0xeba91bbc, 0xef68060b,
    0xd727bbb6, 0xd3e6a601, 0xdea580d8, 0xda649d6f,
    0xc423cd6a, 0xc0e2d0dd, 0xcda1f604, 0xc960ebb3,
    0xbd3e8d7e, 0xb9ff90c9, 0xb4bcb610, 0xb07daba7,
    0xae3afba2, 0xaafbe615, 0xa7b8c0cc, 0xa379dd7b,
    0x9b3660c6, 0x9ff77d71, 0x92b45ba8, 0x9675461f,
    0x8832161a, 0x8cf30bad, 0x81b02d74, 0x857130c3,
    0x5d8a9099, 0x594b8d2e, 0x5408abf7, 0x50c9b640,
    0x4e8ee645, 0x4a4ffbf2, 0x470cdd2b, 0x43cdc09c,
    0x7b827d21, 0x7f436096, 0x7200464f, 0x76c15bf8,
    0x68860bfd, 0x6c47164a, 0x61043093, 0x65c52d24,
    0x119b4be9, 0x155a565e, 0x18197087, 0x1cd86d30,
    0x029f3d35, 0x065e2082, 0x0b1d065b, 0x0fdc1bec,
    0x3793a651, 0x3352bbe6, 0x3e119d3f, 0x3ad08088,
    0x2497d08d, 0x2056cd3a, 0x2d15ebe3, 0x29d4f654,
    0xc5a92679, 0xc1683bce, 0xcc2b1d17, 0xc8ea00a0,
    0xd6ad50a5, 0xd26c4d12, 0xdf2f6bcb, 0xdbee767c,
    0xe3a1cbc1, 0xe760d676, 0xea23f0af, 0xeee2ed18,
    0xf0a5bd1d, 0xf464a0aa, 0xf9278673, 0xfde69bc4,
    0x89b8fd09, 0x8d79e0be, 0x803ac667, 0x84fbdbd0,
    0x9abc8bd5, 0x9e7d9662, 0x933eb0bb, 0x97ffad0c,
    0xafb010b1, 0xab710d06, 0xa6322bdf, 0xa2f33668,
    0xbcb4666d, 0xb8757bda, 0xb5365d03, 0xb1f740b4
]

def crc32(crc, data: bytes):
    for b in data:
        index = ((crc >> 24) ^ b) & 0xFF
        crc = ((crc << 8) & 0xFFFFFFFF) ^ CRC32_TABLE[index]
    return crc & 0xFFFFFFFF

def send_message(msg_type, module_id, cmd_id, seq_id, body=b''):
    payload_len = len(body)
    header = struct.pack(HEADER_FORMAT, msg_type, module_id, cmd_id, seq_id, payload_len)
    packet = header + body
    log_tx(cmd_id, seq_id, payload_len)
    ser.write(packet)
    ser.flush()

def receive_message():
    header_data = ser.read(HEADER_SIZE)
    if len(header_data) < HEADER_SIZE:
        return None

    msg_type, module_id, cmd_id, seq_id, payload_len = struct.unpack(HEADER_FORMAT, header_data)


    body_data = b''
    if payload_len > 0:
        body_data = ser.read(payload_len)
        if len(body_data) < payload_len:
            return None

    return {
        'type': msg_type,
        'module_id': module_id,
        'cmd_id': cmd_id,
        'seq_id': seq_id,
        'payload_len': payload_len,
        'body': body_data
    }

def cmd_write_sd():
    title("CMD_WRITE_SD  (Upload File)")
    filename = input("Source file: ").strip()
    dest_filename = input("Destination filename (on SD): ").strip()

    try:
        with open(filename, 'rb') as f:
            file_data = f.read()
    except Exception as e:
        section("ERROR")
        kv("Reason", str(e))
        return

    total_size = len(file_data)
    chunk_size = 256
    offset = 0
    seq = 1
    chunk_count = 0
    crc_errors = 0
    laptop_crc = 0xFFFFFFFF

    section("INFO")
    kv("Local file", filename)
    kv("SD filename", dest_filename)
    kv("Total size", f"{total_size} ({fmt_bytes(total_size)})")
    kv("Chunk size", f"{chunk_size} B")
    print()

    table_header(["CHNK", "LEN", "STM32_CRC", "PC_CRC", "STATUS"], [4, 7, 12, 12, 10])

    while offset < total_size:
        chunk = file_data[offset:offset + chunk_size]
        chunk_len = len(chunk)
        chunk_padded = chunk.ljust(256, b'\x00')
        dest_filename_bytes = dest_filename.encode().ljust(32, b'\x00')
        body = struct.pack("<32s256sI", dest_filename_bytes, chunk_padded, chunk_len)

        send_message(MSG_REQ, MOD_SD, CURRENT_CMD, seq, body)
        time.sleep(0.05)
        response = receive_message()

        if response is None:
            print("\n" + badge(False) + f" No response on chunk {chunk_count + 1}")
            break

        log_rx(response['cmd_id'], response['seq_id'], response['payload_len'])
        stm32_crc = struct.unpack("<I", response['body'][:4])[0]
        laptop_crc = crc32(laptop_crc, chunk)

        chunk_count += 1
        offset += chunk_len

        ok = (laptop_crc == stm32_crc)
        if not ok:
            crc_errors += 1

        progress_line(chunk_count, chunk_len, stm32_crc, laptop_crc, ok)

        if not ok:
            print("  " + badge(False, "MATCH", "MISMATCH") + f" CRC mismatch at chunk {chunk_count}")
            choice = input("  Continue anyway? (y/n): ").strip().lower()
            if choice != 'y':
                print("  Upload aborted.")
                break

        if response['cmd_id'] == RESP_OK:
            section("SUMMARY")
            kv("Result", badge(crc_errors == 0 and ok, "SUCCESS", "DONE WITH ERRORS"))
            kv("Total chunks", chunk_count)
            kv("Total bytes", f"{total_size} ({fmt_bytes(total_size)})")
            kv("Final CRC32", fmt_crc(laptop_crc))
            kv("CRC errors", crc_errors)
            print(hr("="))
            break

        elif response['cmd_id'] == RESP_CONTINUE:
            seq += 1
            continue
        elif response['cmd_id'] == RESP_ERR:
            section("ERROR")
            kv("Reason", f"STM32 error writing chunk {chunk_count}")
            break
        else:
            section("ERROR")
            kv("Reason", f"Unexpected resp cmd_id: {response['cmd_id']}")
            break

def cmd_read_sd():
    title("CMD_READ_SD  (Download File)")
    filename_input = input("Filename: ").strip()
    save_as = input("Save as: ").strip()

    seq = 1
    total_bytes = 0
    chunk_count = 0
    laptop_crc = 0xFFFFFFFF
    stm32_crc = 0

    body = struct.pack("<32s", filename_input.encode().ljust(32, b'\x00'))

    section("INFO")
    kv("SD filename", filename_input)
    kv("Save as", save_as)
    print()

    table_header(["CHNK", "LEN", "STM32_CRC", "PC_CRC", "STATUS"], [4, 7, 12, 12, 10])

    try:
        with open(save_as, "wb") as f:
            while True:
                send_message(MSG_REQ, MOD_SD, CURRENT_CMD, seq, body)
                time.sleep(0.05)
                response_st = receive_message()

                if response_st is None:
                    print("\n" + badge(False) + " No response received")
                    break

                log_rx(response_st['cmd_id'], response_st['seq_id'], response_st['payload_len'])
                data, data_len, stm32_crc = struct.unpack("<256sII", response_st['body'][:264])

                chunk_count += 1
                total_bytes += data_len
                laptop_crc = crc32(laptop_crc, data[:data_len])
                ok = (laptop_crc == stm32_crc)

                progress_line(chunk_count, data_len, stm32_crc, laptop_crc, ok)
                f.write(data[:data_len])

                if response_st['cmd_id'] == RESP_OK:
                    section("SUMMARY")
                    kv("Result", badge(ok, "SUCCESS", "DONE (CRC MISMATCH)"))
                    kv("Total chunks", chunk_count)
                    kv("Total bytes", f"{total_bytes} ({fmt_bytes(total_bytes)})")
                    kv("Final CRC32", fmt_crc(laptop_crc))
                    kv("Saved as", save_as)
                    print(hr("="))
                    break

                elif response_st['cmd_id'] == RESP_CONTINUE:
                    if not ok:
                        print("  " + badge(False, "MATCH", "MISMATCH") + f" CRC mismatch at chunk {chunk_count}")
                        choice = input("  Continue anyway? (y/n): ").strip().lower()
                        if choice != 'y':
                            print("  Download aborted.")
                            break
                    seq += 1
                    continue
                elif response_st['cmd_id'] == RESP_ERR:
                    section("ERROR")
                    kv("Reason", "STM32 error reading file")
                    break
                else:
                    section("ERROR")
                    kv("Reason", f"Unexpected resp cmd_id: {response_st['cmd_id']}")
                    break
    except Exception as e:
        section("ERROR")
        kv("File write error", str(e))
        return

def cmd_list_files():
    title("CMD_LIST_FILE  (List Files)")
    seq = 1
    file_list = []

    send_message(MSG_REQ, MOD_SD, CURRENT_CMD, seq, b'')

    while True:
        time.sleep(0.1)
        response = receive_message()

        if response is None:
            section("ERROR")
            kv("Reason", "No response received")
            break

        log_rx(response['cmd_id'], response['seq_id'], response['payload_len'])

        if response['cmd_id'] == RESP_CONTINUE:
            filename_bytes = response['body'][:32]
            filename = filename_bytes.rstrip(b'\x00').decode('utf-8', errors='ignore').strip()
            if filename:
                file_list.append(filename)

            seq += 1
            send_message(MSG_REQ, MOD_SD, CURRENT_CMD, seq, b'')

        elif response['cmd_id'] == RESP_OK:
            section("FILES")
            kv("Total files", len(file_list))
            print()

            if not file_list:
                print("  (No files found)")
            else:
                for i, fn in enumerate(file_list, 1):
                    print(f"  {i:>3}. {fn}")
            print(hr("="))
            break

        elif response['cmd_id'] == RESP_ERR:
            section("ERROR")
            kv("Reason", "Error listing files (SD error or directory issue)")
            break
        else:
            section("ERROR")
            kv("Reason", f"Unexpected resp cmd_id={response['cmd_id']}")
            break

    return file_list

def cmd_delete_file():
    title("CMD_DELETE_FILE")
    filename = input("Filename to delete: ").strip()
    confirm = input(f"Delete '{filename}'? (y/n): ").strip().lower()
    if confirm != 'y':
        print("Cancelled.")
        return

    seq = 1
    body = struct.pack("<32s", filename.encode().ljust(32, b'\x00'))

    send_message(MSG_REQ, MOD_SD, CURRENT_CMD, seq, body)
    time.sleep(0.1)
    response = receive_message()

    if response is None:
        section("ERROR")
        kv("Reason", "No response received")
        return

    log_rx(response['cmd_id'], response['seq_id'], response['payload_len'])
    status = struct.unpack("<B", response['body'][:1])[0] if response['payload_len'] >= 1 else RESP_ERR

    section("RESULT")
    kv("File", filename)
    kv("Status", badge(status == RESP_OK, "DELETED", "FAILED"))
    print(hr("="))

def cmd_edit_file():
    title("CMD_EDIT_FILE")
    dest_filename = input("Filename on SD to edit: ").strip()
    try:
        offset = int(input("Byte offset to write at: ").strip())
    except ValueError:
        section("ERROR")
        kv("Reason", "Offset must be an integer")
        return

    source = input("Source file (local): ").strip()

    try:
        with open(source, 'rb') as f:
            new_data = f.read()
    except Exception as e:
        section("ERROR")
        kv("Reason", str(e))
        return

    chunk_size = 256
    offset_cur = offset
    seq = 1

    section("INFO")
    kv("Target file", dest_filename)
    kv("Offset", offset)
    kv("Local source", source)
    kv("Write bytes", f"{len(new_data)} ({fmt_bytes(len(new_data))})")
    print()

    for i in range(0, len(new_data), chunk_size):
        chunk = new_data[i:i + chunk_size]
        chunk_len = len(chunk)
        chunk_padded = chunk.ljust(256, b'\x00')
        dest_bytes = dest_filename.encode().ljust(32, b'\x00')

        body = struct.pack("<32sI256sI", dest_bytes, offset_cur, chunk_padded, chunk_len)

        send_message(MSG_REQ, MOD_SD, CURRENT_CMD, seq, body)
        time.sleep(0.05)
        response = receive_message()

        if response is None:
            section("ERROR")
            kv("Reason", "No response received")
            return

        log_rx(response['cmd_id'], response['seq_id'], response['payload_len'])

        if response['cmd_id'] == RESP_OK:
            new_crc = struct.unpack("<I", response['body'][:4])[0]
            section("RESULT")
            kv("Status", badge(True, "EDIT OK", "EDIT FAIL"))
            kv("New CRC32", fmt_crc(new_crc))
            print(hr("="))
            break
        elif response['cmd_id'] == RESP_ERR:
            section("ERROR")
            kv("Reason", "Edit failed")
            break

        offset_cur += chunk_len
        seq += 1

def cmd_init_sd():
    title("CMD_INIT_SD")
    seq = 1
    send_message(MSG_REQ, MOD_SD, CMD_INIT_SD, seq, b'')
    time.sleep(0.1)
    response = receive_message()
    if response is None:
        section("ERROR")
        kv("Reason", "No response received")
        return
    log_rx(response['cmd_id'], response['seq_id'], response['payload_len'])
    status = struct.unpack("<B", response['body'][:1])[0] if response['payload_len'] >= 1 else RESP_ERR
    section("RESULT")
    kv("Status", badge(status == RESP_OK, "INIT OK", "INIT FAIL"))
    print(hr("="))

def cmd_deinit_sd():
    title("CMD_DEINIT_SD")
    seq = 1
    send_message(MSG_REQ, MOD_SD, CMD_DEINIT_SD, seq, b'')
    time.sleep(0.1)
    response = receive_message()
    if response is None:
        section("ERROR")
        kv("Reason", "No response received")
        return
    log_rx(response['cmd_id'], response['seq_id'], response['payload_len'])
    status = struct.unpack("<B", response['body'][:1])[0] if response['payload_len'] >= 1 else RESP_ERR
    section("RESULT")
    kv("Status", badge(status == RESP_OK, "DEINIT OK", "DEINIT FAIL"))
    print(hr("="))

def cmd_write_config():
    title("CMD_WRITE_CONFIG")

    try:
        circular_size = int(input("CIRCULAR_SIZE: ").strip())
        circular_interval = int(input("CIRCULAR_INTERVAL (seconds): ").strip())
        integrity_interval = int(input("INTEGRITY_CHECK_INTERVAL (seconds): ").strip())
    except ValueError:
        section("ERROR")
        kv("Reason", "Invalid input")
        return

    section("CONFIRM")
    kv("CIRCULAR_SIZE", circular_size)
    kv("CIRCULAR_INTERVAL", f"{circular_interval} ms")
    kv("INTEGRITY_CHECK_INTERVAL", f"{integrity_interval} ms")

    confirm = input("Write to Flash? (y/n): ").strip().lower()
    if confirm != 'y':
        print("Cancelled.")
        return

    seq = 1
    body = struct.pack("<QQQ", circular_size, circular_interval, integrity_interval)

    send_message(MSG_REQ, MOD_FLASH, CMD_WRITE_CONFIG, seq, body)
    time.sleep(0.2)
    response = receive_message()

    if response is None:
        section("ERROR")
        kv("Reason", "No response received")
        return

    log_rx(response['cmd_id'], response['seq_id'], response['payload_len'])
    status = struct.unpack("<B", response['body'][:1])[0] if response['payload_len'] >= 1 else RESP_ERR

    section("RESULT")
    kv("Status", badge(status == RESP_OK, "WRITTEN", "FAILED"))
    if status == RESP_OK:
        kv("Note", "Config persists after reset")
    print(hr("="))

def cmd_read_config():
    title("CMD_READ_CONFIG")

    seq = 1
    send_message(MSG_REQ, MOD_FLASH, CMD_READ_CONFIG, seq, b'')
    time.sleep(0.1)
    response = receive_message()

    if response is None:
        section("ERROR")
        kv("Reason", "No response received")
        return

    log_rx(response['cmd_id'], response['seq_id'], response['payload_len'])
    circular_size, circular_interval, integrity_interval = struct.unpack("<QQQ", response['body'][:24])

    section("CURRENT CONFIG")
    kv("CIRCULAR_SIZE", circular_size)
    kv("CIRCULAR_INTERVAL (ms)", circular_interval)
    kv("INTEGRITY_CHECK_INTERVAL (ms)", integrity_interval)
    print(hr("="))

def print_menu():
    print("\n" + hr("="))
    print("SD Card System Test".center(WIDTH))
    print(hr("="))
    print("  1 - Init SD Card")
    print("  2 - Upload File    ([21] /msp, [22] /obc, [23] /payload)")
    print("  3 - Download File  ([31] /msp, [32] /obc, [33] /payload)")
    print("  4 - List Files     ([41] /msp, [42] /obc, [43] /payload)")
    print("  5 - Delete File    ([51] /msp, [52] /obc, [53] /payload)")
    print("  6 - Read Config")
    print("  7 - Write Config")
    print("  8 - Edit File      ([81] /msp, [82] /obc, [83] /payload)")
    print("  9 - Deinit SD Card")
    print("  q - Quit")
    print(hr("="))

def main():
    try:
        while True:
            print_menu()
            cmd = input("\nEnter command: ").strip()

            if cmd == '1':
                cmd_init_sd()
            elif cmd == '21':
                set_current_cmd(CMD_WRITE_SD_TEST)
                cmd_write_sd()
            elif cmd == '22':
                set_current_cmd(CMD_WRITE_SD_OBC)
                cmd_write_sd()
            elif cmd == '23':
                set_current_cmd(CMD_WRITE_SD_PAYLOAD)
                cmd_write_sd()
            elif cmd == '31':
                set_current_cmd(CMD_READ_SD_TEST)
                cmd_read_sd()
            elif cmd == '32':
                set_current_cmd(CMD_READ_SD_OBC)
                cmd_read_sd()
            elif cmd == '33':
                set_current_cmd(CMD_READ_SD_PAYLOAD)
                cmd_read_sd()
            elif cmd == '41':
                set_current_cmd(CMD_LIST_FILE_TEST)
                cmd_list_files()
            elif cmd == '42':
                set_current_cmd(CMD_LIST_FILE_OBC)
                cmd_list_files()
            elif cmd == '43':
                set_current_cmd(CMD_LIST_FILE_PAYLOAD)
                cmd_list_files()
            elif cmd == '51':
                set_current_cmd(CMD_DEL_FILE_TEST)
                cmd_delete_file()
            elif cmd == '52':
                set_current_cmd(CMD_DEL_FILE_OBC)
                cmd_delete_file()
            elif cmd == '53':
                set_current_cmd(CMD_DEL_FILE_PAYLOAD)
                cmd_delete_file()
            elif cmd == '6':
                cmd_read_config()
            elif cmd == '7':
                cmd_write_config()
            elif cmd == '81':
                set_current_cmd(CMD_EDIT_FILE_TEST)
                cmd_edit_file()
            elif cmd == '82':
                set_current_cmd(CMD_EDIT_FILE_OBC)
                cmd_edit_file()
            elif cmd == '83':
                set_current_cmd(CMD_EDIT_FILE_PAYLOAD)
                cmd_edit_file()
            elif cmd == '9':
                cmd_deinit_sd()
            elif cmd.lower() == 'q':
                break
            else:
                print("\n" + badge(False) + " Invalid command!\n")

    except KeyboardInterrupt:
        print("\n\nInterrupted")
    finally:
        try:
            ser.close()
        except:
            pass
        print("Serial closed\n")

if __name__ == "__main__":
    main()