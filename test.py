import serial
import struct
import time

# Serial Configuration
try:
    ser = serial.Serial("COM4", 115200)
    print(f"✓ Serial port opened: {ser.port}\n")
except Exception as e:
    print(f"✗ Failed to open serial port: {e}")
    exit(1)

# Protocol Constants
MSG_REQ = 0
MSG_RESP = 1

MOD_SD = 0
MOD_FLASH = 1

CMD_INIT_SD = 0
CMD_DEINIT_SD = 1
CMD_WRITE_SD = 2
CMD_READ_SD = 3
CMD_LIST_FILE = 4
CMD_DEL_FILE = 5
CMD_READ_CONFIG = 6
CMD_WRITE_CONFIG = 7
CMD_EDIT_FILE = 8

RESP_OK = 9
RESP_ERR = 1
RESP_CONTINUE = 2

HEADER_FORMAT = "<BBBHH"
HEADER_SIZE = struct.calcsize(HEADER_FORMAT)

# CRC32 Table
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

def crc32(crc, data):
    """Calculate CRC32 MPEG2 (same as STM32)"""
    for b in data:
        index = ((crc >> 24) ^ b) & 0xFF
        crc = ((crc << 8) & 0xFFFFFFFF) ^ CRC32_TABLE[index]
    return crc & 0xFFFFFFFF

def verify_crc(filename, expected_crc):
    """Verify CRC32 of downloaded file"""
    try:
        with open(filename, 'rb') as f:
            file_data = f.read()
        
        calculated_crc = 0xFFFFFFFF
        calculated_crc = crc32(calculated_crc, file_data)
        
        if calculated_crc == expected_crc:
            print(f"✓ CRC32 verification PASSED (0x{calculated_crc:08X})")
            return True
        else:
            print(f"✗ CRC32 verification FAILED!")
            print(f"  Expected:   0x{expected_crc:08X}")
            print(f"  Calculated: 0x{calculated_crc:08X}")
            return False
    except Exception as e:
        print(f"✗ CRC32 verification error: {e}")
        return False

# Core Functions
def send_message(msg_type, module_id, cmd_id, seq_id, body=b''):
    payload_len = len(body)
    header = struct.pack(HEADER_FORMAT, msg_type, module_id, cmd_id, seq_id, payload_len)
    packet = header + body
    
    print(f"[TX] cmd={cmd_id}, seq={seq_id}, len={payload_len}")
    ser.write(packet)
    ser.flush()

def receive_message():
    header_data = ser.read(HEADER_SIZE)
    if len(header_data) < HEADER_SIZE:
        # print("Header len: ", len(header_data))
        return None
    # print("Header len: ", len(header_data))
    
    msg_type, module_id, cmd_id, seq_id, payload_len = struct.unpack(HEADER_FORMAT, header_data)

    # print("Payload len: ", payload_len)
    body_data = b''
    if payload_len > 0:
        body_data = ser.read(payload_len)
        # print("Body list: ", list(body_data))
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

# Command Functions
def cmd_read_sd():
    print("\n" + "="*60)
    print("CMD_READ_SD")
    print("="*60)

    filename_input = input("Filename: ").encode().ljust(32, b'\x00')
    save_as = input("Save as: ")

    seq = 1
    total_bytes = 0
    chunk_count = 0

    laptop_crc = 0xFFFFFFFF
    stm32_crc = 0

    body = struct.pack("<32s", filename_input)

    file_initialized = False  # ✅ ยังไม่สร้าง/เปิดไฟล์จนกว่าจะได้ chunk แรก

    while True:
        send_message(MSG_REQ, MOD_SD, CMD_READ_SD, seq, body)

        time.sleep(0.05)
        response_st = receive_message()

        if response_st is None:
            print("✗ No response received")
            break

        data, data_len, stm32_crc = struct.unpack("<256sII", response_st['body'][:264])

        chunk_count += 1
        total_bytes += data_len

        laptop_crc = crc32(laptop_crc, data[:data_len])

        status = "✓ MATCH" if laptop_crc == stm32_crc else "✗ MISMATCH!"
        print(
            f"[RX] Chunk {chunk_count}: {data_len:3d} bytes | "
            f"STM32: 0x{stm32_crc:08X} | "
            f"Laptop: 0x{laptop_crc:08X} | {status}"
        )

        # ✅ เปิด-เขียน-ปิด ทุก chunk
        if not file_initialized:
            # chunk แรก: สร้างไฟล์ใหม่/ทับไฟล์เดิม
            with open(save_as, "wb") as f:
                f.write(data[:data_len])
            file_initialized = True
        else:
            # chunk ต่อไป: append เพิ่ม
            with open(save_as, "ab") as f:
                f.write(data[:data_len])

        if response_st['cmd_id'] == RESP_OK:
            print("-"*60)
            print(f"✓ Download completed!\n")
            print(f"Total chunks: {chunk_count}")
            print(f"Total bytes:  {total_bytes}")
            print(f"Final CRC32:  0x{laptop_crc:08X}")
            print(f"Saved as:     {save_as}")

            # if laptop_crc == stm32_crc:
            #     print(f"\nCRC VERIFICATION PASSED")
            # else:
            #     print(f"\nCRC VERIFICATION FAILED")
            #     print(f"STM32:  0x{stm32_crc:08X}")
            #     print(f"Laptop: 0x{laptop_crc:08X}")

            print("="*60)
            break

        elif response_st['cmd_id'] == RESP_CONTINUE:
            if laptop_crc != stm32_crc:
                print(f"\n WARNING: CRC mismatch detected at chunk {chunk_count}!")
                print(f"STM32:  0x{stm32_crc:08X}")
                print(f"Laptop: 0x{laptop_crc:08X}")

                choice = input("\nContinue anyway? (y/n): ")
                if choice.lower() != 'y':
                    print("Download aborted.")
                    break

            seq += 1
            continue

        elif response_st['cmd_id'] == RESP_ERR:
            print("✗ Error reading file")
            break

        else:
            print(f"✗ Unexpected cmd_id: {response_st['cmd_id']}")
            break

        
def cmd_list_files():
    print("\n" + "="*60)
    print("CMD_LIST_FILE")
    print("="*60)
    
    seq = 1
    file_list = []
    
    # Send initial request (no body needed)
    send_message(MSG_REQ, MOD_SD, CMD_LIST_FILE, seq, b'')
    
    while True:
        time.sleep(0.1)
        response = receive_message()
        
        if response is None:
            print("✗ No response received")
            break
        
        # Check cmd_id in header to see if more files coming
        if response['cmd_id'] == RESP_CONTINUE:
            # More files coming - extract filename
            filename_bytes = response['body'][:32]
            # Remove null padding
            filename = filename_bytes.rstrip(b'\x00').decode('utf-8', errors='ignore')
            
            if filename:
                file_list.append(filename)
                print(f"[RX] cmd={response['cmd_id']}, seq={response['seq_id']}, len={response['payload_len']}\n - {filename}")
            
            # Send next request
            seq += 1
            send_message(MSG_REQ, MOD_SD, CMD_LIST_FILE, seq, b'')
            
        elif response['cmd_id'] == RESP_OK:
            print(f"[RX] cmd={response['cmd_id']}, seq={response['seq_id']}, len={response['payload_len']}\n")
            # End of list
            print("\n" + "-"*60)
            print(f"Total files: {len(file_list)}")
            
            if file_list:
                print("\nFiles in directory:")
                for i, filename in enumerate(file_list, 1):
                    print(f"  {i}. {filename}")
            else:
                print("  (No files found)")
            
            break
            
        elif response['cmd_id'] == RESP_ERR:
            print("✗ Error listing files (check SD card or directory)")
            break
        
        else:
            print(f"✗ Unexpected response: cmd_id={response['cmd_id']}")
            break
    
    return file_list  
                
def cmd_write_sd():
    print("\n" + "="*60)
    print("CMD_WRITE_SD")
    print("="*60)

    filename = input("Source file: ")
    dest_filename = input("Destination filename (on SD): ")

    try:
        with open(filename, 'rb') as f:
            file_data = f.read()
    except Exception as e:
        print(f"✗ Error reading file: {e}")
        return

    total_size = len(file_data)
    chunk_size = 256
    chunk_count = 0
    offset = 0
    seq = 1
    crc_errors = 0
    
    # Laptop CRC accumulator (เหมือนฝั่ง STM32)
    laptop_crc = 0xFFFFFFFF

    print(f"\nUploading {total_size} bytes...")
    print("-" * 60)

    while offset < total_size:
        # อ่าน chunk จากไฟล์
        chunk = file_data[offset:offset + chunk_size]
        chunk_len = len(chunk)
        
        # Pad to 256 bytes
        chunk_padded = chunk.ljust(256, b'\x00')
        
        # Build body: filename(32) + data(256) + data_len(4)
        dest_filename_bytes = dest_filename.encode().ljust(32, b'\x00')
        body = struct.pack("<32s256sI", dest_filename_bytes, chunk_padded, chunk_len)
        
        # ส่ง request
        send_message(MSG_REQ, MOD_SD, CMD_WRITE_SD, seq, body)
        
        time.sleep(0.05)
        response = receive_message()
        
        if response is None:
            print(f"\n✗ No response for chunk {chunk_count + 1}")
            break
        
        # รับ CRC จาก STM32
        stm32_crc = struct.unpack("<I", response['body'][:4])[0]
        
        # คำนวณ CRC ฝั่ง Laptop (สะสมไปเรื่อยๆ)
        laptop_crc = crc32(laptop_crc, chunk)
        
        chunk_count += 1
        offset += chunk_len
        
        # เปรียบเทียบ CRC
        if laptop_crc == stm32_crc:
            match_symbol = "✓"
            status = "MATCH"
        else:
            match_symbol = "✗"
            status = "MISMATCH!"
            crc_errors += 1
        
        print(f"{match_symbol} Chunk {chunk_count:3d} | "
              f"{chunk_len:3d}B | "
              f"STM32: 0x{stm32_crc:08X} | "
              f"Laptop: 0x{laptop_crc:08X} | {status}")
        
        # ถ้า CRC ไม่ตรง → ถามว่าจะดำเนินการต่อไหม
        if laptop_crc != stm32_crc:
            print(f"\n WARNING: CRC mismatch at chunk {chunk_count}!")
            choice = input("   Continue anyway? (y/n): ")
            if choice.lower() != 'y':
                print("   Upload aborted.")
                break
        
        # Check response cmd_id
        if response['cmd_id'] == RESP_OK:
            # Last chunk
            print("-" * 60)
            print(f"\n✓ Upload completed!")
            print(f"  Total chunks:  {chunk_count}")
            print(f"  Total bytes:   {total_size}")
            print(f"  Final CRC32:   0x{laptop_crc:08X}")
            print(f"  CRC errors:    {crc_errors}")
            
            if crc_errors == 0 and laptop_crc == stm32_crc:
                print(f"  ✓✓✓ INTEGRITY CHECK PASSED ✓✓✓")
            else:
                print(f"  ✗✗✗ INTEGRITY CHECK FAILED ✗✗✗")
            
            print("="*60)
            break
            
        elif response['cmd_id'] == RESP_CONTINUE:
            # More chunks
            seq += 1
            continue
            
        elif response['cmd_id'] == RESP_ERR:
            print(f"\n✗ STM32 error writing chunk {chunk_count}")
            break
        
        else:
            print(f"\n✗ Unexpected cmd_id: {response['cmd_id']}")
            break

def cmd_delete_file():
    print("\n" + "="*60)
    print("CMD_DELETE_FILE")
    print("="*60)

    filename = input("Filename to delete: ")

    # ยืนยันก่อนลบ
    confirm = input(f"\n Delete '{filename}'? (y/n): ")
    if confirm.lower() != 'y':
        print("Cancelled.")
        return

    seq = 1

    # Build body: filename(32)
    filename_bytes = filename.encode().ljust(32, b'\x00')
    body = struct.pack("<32s", filename_bytes)

    # ส่ง request
    send_message(MSG_REQ, MOD_SD, CMD_DEL_FILE, seq, body)

    time.sleep(0.1)
    response = receive_message()

    if response is None:
        print("✗ No response received")
        return

    # เช็ค response
    status = struct.unpack("<B", response['body'][:1])[0]

    print("\n" + "="*60)
    if status == RESP_OK:
        print(f"✓ File '{filename}' deleted successfully!")
        print("  - File removed from SD card")
        print("  - CRC record updated")
    else:
        print(f"✗ Failed to delete '{filename}'")
        print("  Possible reasons:")
        print("  - File does not exist")
        print("  - File is read-only")
        print("  - SD card error")
    print("="*60)

def cmd_edit_file():
    print("\n" + "="*60)
    print("CMD_EDIT_FILE")
    print("="*60)

    dest_filename = input("Filename on SD to edit: ")
    offset = int(input("Byte offset to write at: "))
    source = input("Source file (local): ")

    try:
        with open(source, 'rb') as f:
            new_data = f.read()
    except Exception as e:
        print(f"✗ Error reading file: {e}")
        return

    chunk_size = 256
    offset_cur = offset
    seq = 1

    print(f"\nEditing {len(new_data)} bytes at offset {offset}...")
    print("-"*60)

    for i in range(0, len(new_data), chunk_size):
        chunk = new_data[i:i + chunk_size]
        chunk_len = len(chunk)
        chunk_padded = chunk.ljust(256, b'\x00')

        dest_bytes = dest_filename.encode().ljust(32, b'\x00')
        body = struct.pack("<32sI256sI",
                           dest_bytes,
                           offset_cur,
                           chunk_padded,
                           chunk_len)

        send_message(MSG_REQ, MOD_SD, CMD_EDIT_FILE, seq, body)
        time.sleep(0.05)
        response = receive_message()

        if response is None:
            print("✗ No response")
            return

        if response['cmd_id'] == RESP_OK:
            new_crc = struct.unpack("<I", response['body'][:4])[0]
            print(f"✓ Edit complete | New CRC32: 0x{new_crc:08X}")
            break
        elif response['cmd_id'] == RESP_ERR:
            print("✗ Edit failed")
            return

        offset_cur += chunk_len
        seq += 1


def cmd_write_config():
    print("\n" + "="*60)
    print("CMD_WRITE_CONFIG")
    print("="*60)

    try:
        circular_size = int(input("CIRCULAR_SIZE: "))
        circular_interval = int(input("CIRCULAR_INTERVAL (seconds): "))
        integrity_interval = int(input("INTEGRITY_CHECK_INTERVAL (seconds): "))
    except ValueError:
        print("✗ Invalid input")
        return

    # Confirm
    print("\nConfiguration to write:")
    print(f"  CIRCULAR_SIZE:              {circular_size}")
    print(f"  CIRCULAR_INTERVAL:          {circular_interval}s")
    print(f"  INTEGRITY_CHECK_INTERVAL:   {integrity_interval}s")
    
    confirm = input("\nWrite to Flash? (y/n): ")
    if confirm.lower() != 'y':
        print("Cancelled.")
        return

    seq = 1

    # Build body: 3x uint64_t (24 bytes total)
    body = struct.pack("<QQQ", circular_size, circular_interval, integrity_interval)

    # Send request
    send_message(MSG_REQ, MOD_FLASH, CMD_WRITE_CONFIG, seq, body)

    time.sleep(0.2)
    response = receive_message()

    if response is None:
        print("✗ No response received")
        return

    status = struct.unpack("<B", response['body'][:1])[0]

    print("\n" + "="*60)
    if status == RESP_OK:
        print("✓ Configuration written to Flash successfully!")
        print("  ⚠️  Configuration will persist after reset")
    else:
        print("✗ Failed to write configuration")
        print("  Flash write error occurred")
    print("="*60)


def cmd_read_config():
    print("\n" + "="*60)
    print("CMD_READ_CONFIG")
    print("="*60)

    seq = 1

    # Send request (no body)
    send_message(MSG_REQ, MOD_FLASH, CMD_READ_CONFIG, seq, b'')

    time.sleep(0.1)
    response = receive_message()

    if response is None:
        print("✗ No response received")
        return

    # Parse response: 3x uint64_t (24 bytes)
    circular_size, circular_interval, integrity_interval = struct.unpack("<QQQ", response['body'][:24])

    print("\nCurrent Configuration:")
    print("-" * 60)
    print(f"  CIRCULAR_SIZE:              {circular_size}")
    print(f"  CIRCULAR_INTERVAL:          {circular_interval}s")
    print(f"  INTEGRITY_CHECK_INTERVAL:   {integrity_interval}s")
    print("-" * 60)
    
    # # Convert to readable format
    # if circular_interval > 0 and integrity_interval > 0:
    #     print(f"\nReadable format:")
    #     print(f"  Circular interval:          {circular_interval // 60} minutes ({circular_interval}s)")
    #     print(f"  Integrity check interval:   {integrity_interval // 3600} hours ({integrity_interval}s)")
    print("="*60)

    
# Main Menu
def print_menu():
    print("="*60)
    print("SD Card System Test")
    print("="*60)
    print("  1 - Init SD Card")
    print("  2 - Upload File")
    print("  3 - Download File")
    print("  4 - List Files")
    print("  5 - Delete File")
    print("  6 - Read Config")
    print("  7 - Write Config")
    print("  8 - Edit File")
    print("  9 - Deinit SD Card")
    print("  q - Quit")
    print("="*60)

def main():
    try:
        while True:
            print_menu()
            cmd = input("\nEnter command: ").strip()
            
            if cmd == '2':
                cmd_write_sd()
            elif cmd == '3':
                cmd_read_sd()
            elif cmd == '4':
                cmd_list_files()
            elif cmd == '5':
                cmd_delete_file()
            elif cmd == '6':
                cmd_read_config()
            elif cmd == '7':
                cmd_write_config()
            elif cmd == '8':
                cmd_edit_file()
            elif cmd.lower() == 'q':
                break
            else:
                print("\n✗ Invalid command!\n")
    
    except KeyboardInterrupt:
        print("\n\nInterrupted")
    finally:
        ser.close()
        print("Serial closed\n")

if __name__ == "__main__":
    main()