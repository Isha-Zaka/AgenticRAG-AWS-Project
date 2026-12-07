from app.rag.ingestion import parse_chunks

def test_text(tmp_path):
    path=tmp_path/'policy.txt';path.write_text('Security approval is required. '*100)
    chunks=parse_chunks(path,path.name)
    assert len(chunks)>1
    assert all(c['source']=='policy.txt' for c in chunks)
