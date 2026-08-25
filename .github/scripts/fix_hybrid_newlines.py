from pathlib import Path
p=Path('index.html')
text=p.read_text(encoding='utf-8')
start=text.index('    // LNS（Large Neighborhood Search）')
end=text.index('    function multiStartFullPackings', start)
region=text[start:end]
if '\\n' not in region:
    raise SystemExit('expected literal newline escapes not found in LNS region')
region=region.replace('\\n','\n')
text=text[:start]+region+text[end:]
p.write_text(text,encoding='utf-8')
print('fixed LNS literal newline escapes')
