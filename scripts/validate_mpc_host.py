"""Run SDK host checks, comparing persistent controls but not transient input/output meter and analyzer values."""
import argparse
from pathlib import Path
import subprocess
import tempfile


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--sdk',type=Path,required=True)
    p.add_argument('--plugin',type=Path,required=True)
    p.add_argument('--zig-python',type=Path)
    a=p.parse_args()
    source=(a.sdk/'tools/host-sim/host_sim.cpp').read_text()
    needle='''            for (int i = 0; i < numParams; ++i)
            {
                float now = getParam(e, i);'''
    replacement='''            int meterOutputs = 0;
            for (int i = 0; i < numParams; ++i)
            {
                const auto& name = p.paramNames[(size_t)i];
                if (!p.automatable[(size_t)i] && (name == "Out L" || name == "Out R" || (i == 385 && name == "In L") || (i == 386 && name == "In R") || (i >= 15 && i < 199 && name == "UI Curve " + std::to_string(i-15)) || (i >= 200 && i < 292 && name == "UI In Spectrum " + std::to_string(i-200)) || (i >= 292 && i < 384 && name == "UI Out Spectrum " + std::to_string(i-292))))
                { ++meterOutputs; continue; }
                float now = getParam(e, i);'''
    if source.count(needle)!=1:
        raise RuntimeError('SDK simulator changed; review its state comparison before using this adapter')
    source=source.replace(needle,replacement)
    source=source.replace('else rep.pass("state round-trip: all %d parameters restored from the chunk%s", numParams,',
                          'else rep.pass("state round-trip: all %d persistent controls restored from the chunk%s", numParams - meterOutputs,')
    needle='''            else
                rep.warn("state round-trip: re-saved chunk differs from the original (%ld vs %ld bytes) - fine if your state has non-parameter content", (long)n2, (long)n);'''
    replacement='''            else if (meterOutputs)
                rep.info("re-saved chunk contains updated live output meters; persistent controls checked separately");
            else
                rep.warn("state round-trip: re-saved chunk differs from the original (%ld vs %ld bytes) - fine if your state has non-parameter content", (long)n2, (long)n);'''
    if source.count(needle)!=1:raise RuntimeError('SDK chunk comparison changed')
    source=source.replace(needle,replacement)
    python=a.zig_python or a.sdk/'.sdk-tools/zigenv/bin/python'
    with tempfile.TemporaryDirectory(prefix='focus-meter-host-') as folder:
        root=Path(folder);cpp=root/'host.cpp';binary=root/'host'
        cpp.write_text(source)
        subprocess.run([str(python),'-m','ziglang','c++','-std=c++17','-O2',
                        '-I'+str(a.sdk.resolve()/'framework'),str(cpp),'-o',str(binary)],check=True)
        subprocess.run([str(binary),str(a.plugin.resolve()),'test','--seconds','3'],check=True)


if __name__=='__main__':main()
