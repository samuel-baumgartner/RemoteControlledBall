"""Merge exact per-version V7 and V8 layout proofs."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil

ROOT=Path(__file__).resolve().parents[1]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--v7',required=True,help='CAD-relative independent proof folder')
    parser.add_argument('--v8',required=True,help='CAD-relative independent proof folder')
    args=parser.parse_args()
    current=json.loads((ROOT/'functional_release.json').read_text())
    sources={7:ROOT/args.v7,8:ROOT/args.v8}
    spec={r['version']:r for r in json.loads((ROOT/'revision_layout_candidates.json').read_text())['models']}
    assert set(spec)=={7,8}
    release={r['version']:r for r in current['models']}
    motion=[];startup=[];balance=[];proofs=[]
    for v,source in sources.items():
        proof=json.loads((source/'parent_integrity.json').read_text());assert proof['ready']
        row=next(r for r in json.loads((source/'motion_panel_report.json').read_text()) if r['version']==v)
        saved=next(r for r in json.loads((source/'addon_startup_report.json').read_text())['models'] if r['version']==v)
        expected=spec[v] if v in spec else {'model_sha256':release[v]['sha256'],'generator_sha256':release[v]['generator_sha256'],'module':Path(release[v]['generator']).stem}
        assert (row['model_sha256'],row['generator_sha256'],row['generator_module'])==(expected['model_sha256'],expected['generator_sha256'],expected['module'])
        assert row['colors_preserved'] and row['motion_panel_visible'] and saved['proxy_module']==expected['module']
        if v in (7, 8):
            b=next(r for r in json.loads((source/'parent_balance_report.json').read_text())['models'] if r['version']==v)
            assert b['candidate_sha256']==expected['model_sha256'] and b['revision']=='layout' and b['extrema_difference_deg']<=.25
            balance.append(b)
        proofs.append({'version':v,'source':str(source.relative_to(ROOT)),'parent_integrity_sha256':sha(source/'parent_integrity.json')})
        motion.append(row);startup.append(saved)
    output=ROOT/'validation_common'/('layout_release_verification_'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S'))
    output.mkdir()
    for v,source in sources.items():
        for filename in (f'v{v}_initial_reopened.png',f'v{v}_motion_panel.png'):
            assert (source/filename).is_file();shutil.copy2(source/filename,output/filename)
    def write(name,value):(output/name).write_text(json.dumps(value,indent=2)+'\n')
    write('motion_panel_report.json',motion)
    write('addon_startup_report.json',{'models':startup,'scope':'Fresh startup for each exact revised model.'})
    write('parent_balance_report.json',{'ready':True,'models':balance,'nominal_extrema_tolerance_deg':.25})
    write('parent_integrity.json',{'ready':True,'proofs':proofs,'expected':list(spec.values()),'scope':'Exact existing-mass V7/V8 layouts and stronger V8 attachments; fresh startup, visible motion panel, coupled motion, colors/camera, independent actual-BOM nominal lean.'})
    print(output.relative_to(ROOT))


if __name__=='__main__':main()
