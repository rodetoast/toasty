"""Nested split planning and optional actual Aseprite on temporary synthetic files."""
import argparse
import json
from pathlib import Path
import struct
import tempfile
import unittest

import split_engine as engine
from test_split_engine import MockBackend


def tags(spec):
    return [dict(name=name, first=first, last=last) for name, first, last in spec]


EXAMPLES = [
    ('Idle',1,4), ('Same',5,11), ('Same',5,11), ('Ready',6,8),
    ('Attack',9,14), ('Recovery',14,16), ('End',17,20),
]


class NestedTests(unittest.TestCase):
    def test_overlap_chain_equal_and_enclosed_ranges(self):
        source = tags(EXAMPLES)
        groups = engine.validate_tags(20,source)
        self.assertEqual([(g['first'],g['last']) for g in groups],[(1,4),(5,16),(17,20)])
        rows = engine.boundary_rows(source,groups)
        self.assertEqual(rows[1],('safe',None))
        self.assertEqual(rows[4],('crossing',2))
        self.assertEqual(rows[6],('safe',None))
        self.assertEqual(rows[7],('end',None))

    def test_duplicate_rows_for_same_safe_cut(self):
        source = tags([('A',1,4),('Copy',1,4),('B',5,8)])
        groups = engine.validate_tags(8,source)
        self.assertEqual(engine.boundary_rows(source,groups),
                         {1:('safe',None),2:('duplicate',None),3:('end',None)})
        plan = engine.preview_plan('a.ase',source,8,mode='manual',boundaries=[1,2])
        self.assertEqual([f['frame_range'] for f in plan['files']],[[1,4],[5,8]])

    def test_out_of_order_membership_not_misreported_as_range(self):
        source = tags([EXAMPLES[i] for i in (6,1,0,2,3,4,5)])
        plan=engine.preview_plan('a.ase',source,20,output_count=3)
        self.assertEqual([f['tag_indices'] for f in plan['files']],[[3],[2,4,5,6,7],[1]])
        self.assertIsNone(plan['files'][1]['tag_range'])

    def test_crossing_cut_and_impossible_count_fail(self):
        for kwargs, status in ((dict(mode='manual',boundaries=[4]),'invalid_boundary'),
                               (dict(output_count=4),'invalid_output_count')):
            with self.assertRaises(engine.SplitFailure) as error:
                engine.preview_plan('a.ase',tags(EXAMPLES),20,**kwargs)
            self.assertEqual(error.exception.status,status)
        with self.assertRaises(engine.SplitFailure) as error:
            engine.preview_plan('a.ase',tags([('Full',1,20),*EXAMPLES]),20)
        self.assertEqual(error.exception.details['max_outputs'],1)
        for spec in ([('A',2,20)], [('A',1,4),('B',6,20)], [('A',1,19)]):
            with self.assertRaises(engine.SplitFailure):
                engine.validate_tags(20,tags(spec))

    def test_verification_failure_never_publishes(self):
        with tempfile.TemporaryDirectory() as tmp:
            source=Path(tmp)/'sprite.aseprite'
            source.write_bytes(b'synthetic mock input')
            result=engine.split_file(source,backend=MockBackend(tags(EXAMPLES),corrupt=True),output_count=3)
            self.assertEqual(result.status,'verification_failed')
            self.assertTrue(result.original_unchanged)
            self.assertEqual(list(Path(tmp).iterdir()),[source])


def create_sprite(executable, root, name, spec, *, metadata=True):
    target=root/name
    setup=root/'create.lua'
    lua_tags=','.join('{%s,%d,%d}'%(json.dumps(name),first,last) for name,first,last in spec)
    setup.write_text('''
local s=Sprite(4,4,ColorMode.RGB)
for i=1,20 do
  local f=i==1 and s.frames[1] or s:newEmptyFrame()
  f.duration=(40+i)/1000
  local img=Image(4,4,ColorMode.RGB)
  img:drawPixel(i%4,1,app.pixelColor.rgba(i*10,120,80,255))
  s:newCel(s.layers[1],f,img,Point(0,0))
end
for i,v in ipairs({''' + lua_tags + '''}) do
  local t=s:newTag(v[2],v[3])
  t.name=v[1]; t.repeats=i
  ''' + ('t.data="note-"..i; t.color=Color{r=i*20,g=50,b=100,a=255}' if metadata else '') + '''
  t.aniDir=({AniDir.FORWARD,AniDir.REVERSE,AniDir.PING_PONG,AniDir.PING_PONG_REVERSE})[(i-1)%4+1]
  if v[1]=="Same" then t.repeats=2; t.aniDir=AniDir.REVERSE end
end
s:saveAs(app.params.output)
''',encoding='utf-8')
    import subprocess
    run=subprocess.run([str(executable),'-b','--script-param',f'output={target}','--script',str(setup)],
                       capture_output=True,timeout=45)
    assert run.returncode == 0 and target.is_file(), (run.stdout,run.stderr)
    # A new Sprite's first save lacks some metadata written after opening it from disk.
    normalized=root/('canonical-'+name)
    engine.AsepriteBackend(executable).extract(target,normalized,1,20,root)
    normalized.replace(target)
    return target


def reorder_fixture(source, order):
    """Reorder only metadata-free tag records in a synthetic test fixture."""
    data=bytearray(source.read_bytes())
    pos=144
    end=128+struct.unpack_from('<I',data,128)[0]
    while pos<end:
        length,kind=struct.unpack_from('<IH',data,pos)
        if kind==0x2018:
            count=struct.unpack_from('<H',data,pos+6)[0]
            cursor=pos+16
            entries=[]
            for _ in range(count):
                size=19+struct.unpack_from('<H',data,cursor+17)[0]
                entries.append(data[cursor:cursor+size])
                cursor+=size
            assert cursor==pos+length and sorted(order)==list(range(count))
            data[pos+16:cursor]=b''.join(entries[i] for i in order)
            source.write_bytes(data)
            return
        pos+=length
    raise AssertionError('fixture has no tag chunk')


def integration(executable):
    with tempfile.TemporaryDirectory(prefix='atm_nested_') as temp:
        root=Path(temp)
        backend=engine.AsepriteBackend(executable)
        source=create_sprite(executable,root,'nested.aseprite',EXAMPLES)
        before=engine.sha256(source)
        original=backend.inspect(source,root)
        assert len(original['tags'])==len(EXAMPLES)
        assert [t['name'] for t in original['tags']].count('Same')==2
        assert len({t['direction'] for t in original['tags']})==4
        assert all(t['data'].startswith('note-') and t['repeats'] for t in original['tags'])
        info=engine.inspect_file(source,executable,backend=backend)
        assert info.status=='ready' and info.details['max_outputs']==3,info
        automatic=engine.split_file(source,backend=backend,output_count=3)
        assert automatic.success, automatic
        rows=engine.boundary_rows(original['tags'],engine.validate_tags(20,original['tags']))
        safe=[i for i,(state,_) in rows.items() if state=='safe']
        manual=engine.split_file(source,backend=backend,mode='manual',boundaries=safe[:1],output_dir=root/'manual')
        assert manual.success,manual
        for result in (automatic,manual):
            assert result.original_unchanged and all(all(o['verification'].values()) for o in result.outputs)
            assert sorted(i for o in result.outputs for i in o['tag_indices'])==list(range(1,8))
        for label,kwargs,status in (
            ('too-many',dict(output_count=4),'invalid_output_count'),
            ('crossing',dict(mode='manual',boundaries=[next(i for i,(s,_) in rows.items() if s=='crossing')]),'invalid_boundary')):
            result=engine.split_file(source,backend=backend,output_dir=root/label,**kwargs)
            assert result.status==status and not (root/label).exists(),result
        full=create_sprite(executable,root,'full.aseprite',[('Full',1,20),*EXAMPLES])
        result=engine.split_file(full,backend=backend,output_count=2)
        assert result.status=='invalid_output_count' and result.details['max_outputs']==1 and result.original_unchanged,result
        unordered=create_sprite(executable,root,'unordered.aseprite',EXAMPLES,metadata=False)
        reorder_fixture(unordered,[6,1,0,2,3,4,5])
        unordered_hash=engine.sha256(unordered)
        out_of_order=engine.split_file(unordered,backend=backend,output_count=3)
        assert out_of_order.success,out_of_order
        assert [o['tag_indices'] for o in out_of_order.outputs]==[[3],[2,4,5,6,7],[1]]
        assert engine.sha256(unordered)==unordered_hash
        reversed_inner=create_sprite(executable,root,'reversed-inner.aseprite',EXAMPLES,metadata=False)
        reorder_fixture(reversed_inner,[0,3,1,2,4,5,6])
        before_inner=engine.sha256(reversed_inner)
        inner=engine.split_file(reversed_inner,backend=backend,output_count=3)
        assert inner.success or (inner.status=='verification_failed' and not (root/'reversed-inner_split').exists()),inner
        assert engine.sha256(reversed_inner)==before_inner
        assert engine.sha256(source)==before
        print(json.dumps(dict(host=original['version'],api=original['api'],
            auto=[o['frame_range'] for o in automatic.outputs],manual=[o['frame_range'] for o in manual.outputs],
            attributes=sorted(automatic.outputs[0]['verification']), raw_order=out_of_order.status,
            within_segment_order=inner.status,original_unchanged=True),indent=2))


if __name__ == '__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--aseprite',type=Path)
    args,rest=parser.parse_known_args()
    result=unittest.main(argv=[__file__,*rest],exit=False).result
    if not result.wasSuccessful():
        raise SystemExit(1)
    if args.aseprite:
        integration(args.aseprite)
