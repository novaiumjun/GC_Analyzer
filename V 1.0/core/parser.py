import struct
import numpy as np
from dataclasses import dataclass
from typing import Optional, Dict, Any, Tuple

@dataclass
class Chromatogram:
    retention_time: np.ndarray
    intensity: np.ndarray
    metadata: Dict[str, Any]

def get_agilent_offsets(version: str) -> Dict[str, int]:
    """获取不同版本.ch文件的元数据偏移量"""
    if version in ("179", "179_4b", "179_8b", "181"):
        return {
            "version": 326, "file_type": 347, "sample_name": 858,
            "operator": 1880, "date": 2391, "instrument": 2492,
            "method": 2574, "software": 3089, "units": 4172,
            "signal": 4213, "num_times": 278, "rt_first": 282,
            "rt_last": 286, "scaling_factor": 4732, "intercept": 4724,
            "data_start": 4096
        }
    elif version == "130":
        return {
            "version": 326, "file_type": 347, "sample_name": 858,
            "operator": 1880, "date": 2391, "inlet": 2492,
            "instrument": 2533, "method": 2574, "software": 3089,
            "software_version": 3601, "software_revision": 3802,
            "vial": 4054, "units": 4172, "signal": 4213,
            "intercept": 4110, "scaling_factor": 4732
        }
    elif version == "30":
        return {
            "version": 0, "file_type": 4, "sample_name": 24,
            "operator": 148, "date": 178, "detector_model": 208,
            "instrument": 218, "method": 228, "software": 322,
            "software_version": 355, "software_revision": 405,
            "units": 580, "signal": 596, "intercept": 636,
            "scaling_factor": 644, "data_start": 1024
        }
    elif version in ("8", "81"):
        return {
            "version": 0, "file_type": 4, "sample_name": 24,
            "description": 86, "operator": 148, "date": 178,
            "detector_model": 208, "instrument": 218, "method": 228,
            "units": 580, "num_times": 278, "rt_first": 282,
            "rt_last": 286, "scaling_toggle": 542, "scaling_factor": 644,
            "intercept": 636, "data_start": 1024 if version == "8" else 4096
        }
    else:
        raise ValueError(f"Unsupported version: {version}")

def read_cs_string(f, type_: int = 1, pos: Optional[int] = None) -> Optional[str]:
    """读取ChemStation字符串"""
    if pos is not None:
        f.seek(pos)
    n = ord(f.read(1))
    if n == 0:
        return ""
    try:
        if type_ == 1:
            raw = f.read(n)
            return raw.decode('latin-1')
        else:
            raw = f.read(n * 2)
            return raw[::2].decode('latin-1')
    except:
        return None

def decode_delta(f, offset: int) -> np.ndarray:
    """解码Delta编码数组"""
    f.seek(0, 2)
    fsize = f.tell()
    f.seek(offset)
    
    signal = []
    buffer = [0, 0, 0, 0]
    
    while True:
        head = ord(f.read(1))
        if head != 0x10:
            break
        buffer[1] = buffer[3]
        segment_length = ord(f.read(1))
        
        for _ in range(segment_length):
            val = struct.unpack('>h', f.read(2))[0]
            if val != -32768:
                buffer[1] += val
            else:
                buffer[1] = struct.unpack('>i', f.read(4))[0]
            signal.append(buffer[1])
        buffer[3] = buffer[1]
    
    return np.array(signal, dtype=np.float64)

def decode_double_delta(f, offset: int) -> np.ndarray:
    """解码Double Delta编码数组"""
    f.seek(0, 2)
    fsize = f.tell()
    f.seek(offset)
    
    signal = []
    buffer = [0, 0, 0]
    
    while f.tell() < fsize:
        buffer[2] = struct.unpack('>h', f.read(2))[0]
        if buffer[2] != 32767:
            buffer[1] += buffer[2]
            buffer[0] += buffer[1]
        else:
            high = struct.unpack('>h', f.read(2))[0]
            low = struct.unpack('>I', f.read(4))[0]
            buffer[0] = high * 4294967296 + low
            buffer[1] = 0
        signal.append(buffer[0])
    
    return np.array(signal, dtype=np.float64)

def decode_double_array_4byte(f, offset: int) -> np.ndarray:
    """解码4字节双精度数组"""
    f.seek(0, 2)
    fsize = f.tell()
    f.seek(6144)
    n = (fsize - 6144) // 4
    signal = struct.unpack('<' + 'f' * n, f.read(n * 4))
    return np.array(signal[1::2], dtype=np.float64)

def decode_double_array_8byte(f, offset: int) -> np.ndarray:
    """解码8字节双精度数组"""
    f.seek(0, 2)
    fsize = f.tell()
    f.seek(6144)
    n = (fsize - 6144) // 8
    signal = struct.unpack('<' + 'd' * n, f.read(n * 8))
    return np.array(signal, dtype=np.float64)

def read_chemstation_ch(path: str, scale: bool = True) -> Chromatogram:
    """读取安捷伦ChemStation .ch文件"""
    with open(path, 'rb') as f:
        version = read_cs_string(f, type_=1)
        if version not in ("8", "81", "30", "130", "179", "181"):
            raise ValueError(f"Unsupported file version: {version}")
        
        if version == "179":
            f.seek(347)
            filetype = read_cs_string(f, type_=2)[:2]
            if filetype == "OL":
                version = "179_8b"
            elif filetype == "GC":
                offsets = get_agilent_offsets(version)
                f.seek(offsets["software"])
                soft = read_cs_string(f, type_=2)
                chemstation_version = soft.split()[0] if soft else ""
                version = "179_8b" if chemstation_version == "Mustang" else "179_4b"
        
        decoder_map = {
            "8": decode_delta, "81": decode_double_delta, "30": decode_delta,
            "130": decode_delta, "181": decode_double_delta,
            "179_4b": decode_double_array_4byte, "179_8b": decode_double_array_8byte
        }
        decoder = decoder_map[version]
        
        f.seek(264)
        offset = (struct.unpack('>I', f.read(4))[0] - 1) * 512
        
        data = decoder(f, offset)
        
        f.seek(282)
        if version in ("8", "30", "130"):
            xmin = struct.unpack('>i', f.read(4))[0] / 60000.0
            xmax = struct.unpack('>i', f.read(4))[0] / 60000.0
        else:
            xmin = struct.unpack('>f', f.read(4))[0] / 60000.0
            xmax = struct.unpack('>f', f.read(4))[0] / 60000.0
        
        times = np.linspace(xmin, xmax, len(data))
        
        offsets = get_agilent_offsets(version)
        f.seek(offsets["intercept"])
        intercept = struct.unpack('>d', f.read(8))[0]
        if np.isnan(intercept):
            intercept = 0.0
        
        f.seek(offsets["scaling_factor"])
        scaling_factor = struct.unpack('>d', f.read(8))[0]
        
        if version == "8":
            f.seek(offsets["scaling_toggle"])
            st = struct.unpack('>I', f.read(4))[0]
            if st in (1, 2, 3):
                scaling_factor = 1.33321110047553
        
        if scale:
            data = data * scaling_factor + intercept
        
        metadata = {"version": version, "intensity_multiplier": scaling_factor, "time_range": (xmin, xmax)}
        
        meta_fields = {
            "8": ["version", "file_type", "sample_name", "description", "operator", "date", "detector_model", "instrument", "method", "units"],
            "81": ["version", "file_type", "sample_name", "description", "operator", "date", "detector_model", "instrument", "method", "units"],
            "30": ["version", "file_type", "sample_name", "operator", "date", "detector_model", "instrument", "method", "software", "software_version", "software_revision", "units", "signal"],
            "130": ["version", "file_type", "sample_name", "operator", "date", "inlet", "instrument", "method", "software", "software_version", "software_revision", "vial", "units", "signal"],
            "179_4b": ["version", "file_type", "sample_name", "operator", "date", "instrument", "method", "software", "units", "signal"],
            "179_8b": ["version", "file_type", "sample_name", "operator", "date", "instrument", "method", "software", "units", "signal"],
            "181": ["version", "file_type", "sample_name", "operator", "date", "instrument", "method", "software", "units", "signal"]
        }
        
        fields = meta_fields.get(version, [])
        str_type = 1 if version in ("8", "30", "81") else 2
        
        for field in fields:
            if field in offsets:
                val = read_cs_string(f, type_=str_type, pos=offsets[field])
                if val:
                    metadata[field] = val
        
        return Chromatogram(retention_time=times, intensity=data, metadata=metadata)