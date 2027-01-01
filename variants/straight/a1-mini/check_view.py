import subprocess,tempfile,pathlib,os
p=pathlib.Path('A1-mini.html').resolve()
s=p.read_text()
js=s.split('<script>')[1].split('</script>')[0]
subprocess.run(['node','--check'],input=js.encode(),check=True)
with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as temp:
    t=pathlib.Path(temp)
    h=t/'test.html'
    h.write_text(s.replace('</script>',"""if(document.body.dataset.loaded==='ok'){
    const buttons=document.querySelectorAll('nav button')
    if(buttons.length!==7)throw Error('views')
    for(let b of buttons)b.click()
    buttons[1].click()
    if($('gap').valueAsNumber!==0)throw Error('join')
    buttons[4].click()
    if(!$('Cover').checked||$('Base').checked)throw Error('cover')
    buttons[5].click()
    if(!$('Base').checked||$('Cover').checked)throw Error('tray')
    $('gap').value=35;$('gap').oninput()
    buttons[6].click()
    if(!$('transparency').valueAsNumber)throw Error('alpha')
    $('reset').click()
    if(g.getError()===0)document.body.dataset.test='passed'
  }</script>"""))
    r=subprocess.run([os.environ['CHROME'],'--headless','--no-first-run','--disable-background-networking','--disable-extensions','--enable-unsafe-swiftshader','--user-data-dir='+str(t/'profile'),'--dump-dom',h.as_uri()],capture_output=True,timeout=60)
    print(r.returncode,b'data-loaded="ok"' in r.stdout,b'data-test="passed"' in r.stdout)
    assert r.returncode==0 and b'data-test="passed"' in r.stdout
