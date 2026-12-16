import ctypes
from pathlib import Path
import numpy as np

DEFAULTS={'bypass':False,'threshold':0.,'auto_gain':'Auto ','output':0.,'speed':10.,'knee':'Soft ',
          'priority':0.,'tilt':0.,'mix':100.,'priority_freq':1000.,'priority_type':'Bell ','priority_on_off':'On '}

class Core:
    def __init__(self,library,rate):
        self.lib=ctypes.CDLL(str(Path(library).resolve()))
        self.lib.focus_core_new.argtypes=[ctypes.c_float];self.lib.focus_core_new.restype=ctypes.c_void_p
        self.lib.focus_core_free.argtypes=[ctypes.c_void_p];self.lib.focus_core_free.restype=None
        self.lib.focus_core_latency.argtypes=[ctypes.c_void_p];self.lib.focus_core_latency.restype=ctypes.c_int
        fp=ctypes.POINTER(ctypes.c_float)
        self.lib.focus_core_process.argtypes=[ctypes.c_void_p,fp,fp,ctypes.c_size_t,fp];self.lib.focus_core_process.restype=None
        self.handle=self.lib.focus_core_new(rate)
        if not self.handle:raise RuntimeError('Core preparation failed')
        self.latency=self.lib.focus_core_latency(self.handle)
    def close(self):
        if self.handle:self.lib.focus_core_free(self.handle);self.handle=None
    def process(self,x,controls):
        p=DEFAULTS|controls
        values=np.array([p['bypass'],p['threshold'],p['auto_gain']=='Auto ',p['output'],p['speed'],
                         ['Hard ','Soft '].index(p['knee']),p['priority'],p['tilt'],p['mix'],p['priority_freq'],
                         ['Bell ','Lo-Shelf ','Hi-Shelf '].index(p['priority_type']),p['priority_on_off']=='On '],np.float32)
        left=np.array(x[:,0],dtype=np.float32,copy=True,order='C');right=np.array(x[:,1],dtype=np.float32,copy=True,order='C')
        fp=ctypes.POINTER(ctypes.c_float)
        self.lib.focus_core_process(self.handle,left.ctypes.data_as(fp),right.ctypes.data_as(fp),len(x),values.ctypes.data_as(fp))
        return np.stack([left,right],axis=1)
    def __enter__(self):return self
    def __exit__(self,*_):self.close()

def render(library,x,rate,settings,segment_frames=24576,block=512):
    with Core(library,rate) as core:
        pieces=[]
        offset=0
        while offset<len(x):
            segment=offset//segment_frames
            end=min(offset+block,len(x),(segment+1)*segment_frames)
            pieces.append(core.process(x[offset:end],settings(segment)))
            offset=end
        return np.concatenate(pieces)
