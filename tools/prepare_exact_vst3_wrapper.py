#!/usr/bin/env python3
"""Generate a build-local wrapper; never overwrite or edit the JUCE checkout."""
import argparse,hashlib
from pathlib import Path
PIN='16031325b31be2e32b23689f07338bd6c631941475b9bbf87d176d1f2565c202'
def generate(source,destination):
 source=Path(source).resolve();destination=Path(destination).resolve()
 if source.parent.name!='juce_audio_plugin_client' or source.parent.parent.name!='modules':
  raise ValueError('unexpected JUCE wrapper layout')
 sdk_root=source.parents[2]
 if destination==sdk_root or sdk_root in destination.parents:
  raise ValueError('output must be outside the entire JUCE checkout')
 data=source.read_bytes()
 if hashlib.sha256(data).hexdigest()!=PIN:raise ValueError('unreviewed JUCE VST3 wrapper hash')
 text=data.decode('utf-8');nl='\r\n'if '\r\n'in text else'\n'
 anchor='static void setValueAndNotifyIfChanged (AudioProcessorParameter& param, float newValue)'+nl+'{'+nl+'    if (approximatelyEqual (param.getValue(), newValue))'
 replacement=anchor.replace('approximatelyEqual (param.getValue(), newValue)','focus_vst3::redundantUpdate (param, newValue)')
 if text.count(anchor)!=1:raise ValueError('unexpected wrapper helper shape')
 text=text.replace(anchor,replacement)
 include='#include <juce_core/system/juce_TargetPlatform.h>'
 if text.count(include)!=1:raise ValueError('unexpected wrapper include shape')
 # JUCE declarations must precede our helper's approximatelyEqual lookup.
 boundary='namespace juce'+nl+'{'
 if text.count(boundary)!=1:raise ValueError('unexpected namespace boundary')
 text=text.replace(boundary,'#include <focus/exact_vst3_delivery.hpp>'+nl+nl+boundary)
 encoded=text.encode('utf-8')
 if destination.exists():
  if destination.read_bytes()!=encoded:raise ValueError('refuse to overwrite a different existing wrapper')
  return
 destination.parent.mkdir(parents=True,exist_ok=True)
 with destination.open('xb') as output:output.write(encoded)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--source',required=True);p.add_argument('--destination',required=True);a=p.parse_args();generate(a.source,a.destination)
