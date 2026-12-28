#!/usr/bin/env node
'use strict';
// Load only the bundled, pinned workbook generator, never a user-supplied script.
const fs = require('node:fs');
const path = require('node:path');
const {createHash} = require('node:crypto');
const vm = require('node:vm');
const topics = ['hsi','particles','optics','vibration','quant','physics','chemistry'];
function workbook() {
  const file = path.join(__dirname,'..','assets','SCI模板库与写作指南.html');
  const data = fs.readFileSync(file);
  const hash = createHash('sha256').update(data).digest('hex');
  if (hash !== '33bf64e8b5fc6d95ca19735c7854facc0d87b4cc3dfef88766a821e76213c22b')
    throw new Error('内置资料库内容已变化，请核对来源和生成器后再使用。');
  const html = data.toString('utf8');
  const start = html.indexOf('const DB=[');
  const end = html.indexOf('const $=id=>document.getElementById',start);
  if (start < 0 || end < start) throw new Error('未识别内置资料库结构。');
  return vm.runInNewContext('"use strict";\n'+html.slice(start,end)+'\n({DB,routes,kind,journal,wrule,pages,word,latex,sentences})',
    {TextEncoder},{timeout:3000,contextCodeGeneration:{strings:false,wasm:false}});
}
function help() {
  return [
    'node sci.cjs list',
    'node sci.cjs brief TOPIC [--journal CODE]',
    'node sci.cjs sources [关键词或编号]',
    'node sci.cjs template TOPIC [--journal CODE] [--english] [--no-theory] [--no-model] [--no-si] [--out NEW.docx|NEW.tex|NEW.md]',
    '不指定 --out 时输出 Markdown。模板含示例动作，只能按真实研究改写。'
  ].join('\n');
}
function markdown(ps) {
  return ps.flat().map(([style,t])=>{
    if(style==='table'){
      const rows=t.map(row=>'| '+row.map(s=>s.replaceAll('|','\\|')).join(' | ')+' |');
      rows.splice(1,0,'| '+t[0].map(()=>'---').join(' | ')+' |');
      return rows.join('\n');
    }
    const marks={Title:'# ',Heading1:'## ',Heading2:'### ',Guide:'> '};
    return (marks[style]||'')+t;
  }).join('\n\n')+'\n';
}
function main(args){
  const action=args.shift();
  if(!action||['help','--help','-h'].includes(action))return console.log(help());
  const b=workbook();
  if(action==='list') {
    if(args.length)throw new Error(help());
    console.log(topics.map((k,i)=>k+'  '+b.routes[i][0]).join('\n'));
    console.log(Object.entries(b.journal).map(([id,name])=>id+'  '+name).join('\n'));
    return;
  }
  if(action==='sources'){
    const keys=args.join(' ').toLowerCase().trim().split(/\s+/);
    const hit=b.DB.filter(r=>keys.length===1&&r[0].toLowerCase()===keys[0]);
    const rows=hit.length?hit:b.DB.filter(r=>keys.every(k=>(r.slice(2).join(' ')+' '+b.kind[+r[1]]).toLowerCase().includes(k)));
    console.log('内置资料匹配 '+rows.length+' / '+b.DB.length+'，请打开原文核实现行要求。');
    for(const [id,k,area,title,format,source,license,url,note,extra] of rows){
      console.log('\n'+[id,title,b.kind[+k],area,format,source,license].join(' · ')+'\n'+note+'\n'+url+(extra?'\n'+extra:''));
    }
    return;
  }
  if(!['brief','template'].includes(action))throw new Error(help());
  const i=topics.indexOf(args.shift());
  if(i<0)throw new Error('研究方向应选 '+topics.join(', '));
  const opts=Object.create(null);
  while(args.length){
    const k=args.shift();
    if(k in opts)throw new Error('重复选项 '+k);
    if(k==='--journal'||(action==='template'&&k==='--out')){
      if(!args[0]||args[0].startsWith('--'))throw new Error('缺少选项值 '+k);
      opts[k]=args.shift();
    }else if(action==='template'&&['--english','--no-si','--no-theory','--no-model'].includes(k)){
      opts[k]=true;
    }else throw new Error('未知选项 '+k);
  }
  const j=opts['--journal']||'none';
  if(!Object.hasOwn(b.journal,j))throw new Error('未知期刊代码，请使用 list。');
  if(action==='brief'){
    const r=b.routes[i];
    console.log([r[0]+' / '+b.journal[j],r[2],b.wrule(j),j==='none'?'':b.DB.find(d=>d[0]===j)[7],
      '拟题示例',r[1],'七句摘要句架（实际未做的步骤应删除）',...b.sentences(i).map((s,n)=>String(n+1)+'. '+s),
      '方法与证据核对',r[7],r[10],r[13],r[19],r[23],'建议图序',r[25],'建议追溯字段',r[24],'资料编号 '+r[26]
    ].filter(Boolean).join('\n'));
    return;
  }
  const tips=!opts['--english'];
  const ps=b.pages(i,j,tips,!opts['--no-si'],!opts['--no-model'],!opts['--no-theory']);
  if(!opts['--out'])return process.stdout.write(markdown(ps));
  const dest=path.resolve(opts['--out']);
  const ext=path.extname(dest).toLowerCase();
  if(!['.docx','.tex','.md'].includes(ext))throw new Error('仅支持 .docx / .tex / .md');
  const root=fs.realpathSync(path.join(__dirname,'..'));
  const parent=fs.realpathSync(path.dirname(dest));
  const rel=path.relative(root,parent);
  if(!rel||!(rel==='..'||rel.startsWith('..'+path.sep)||path.isAbsolute(rel)))throw new Error('请选择项目中的新文件，不要写进技能目录。');
  const data=ext==='.docx'?Buffer.from(b.word(ps,tips)):ext==='.tex'?b.latex(ps):markdown(ps);
  fs.writeFileSync(dest,data,{flag:'wx'});
  console.log(dest);
}
if(require.main===module)try{main(process.argv.slice(2));}catch(err){
  console.error(err.code==='EEXIST'?'文件已存在，未覆盖。':err.message);
  process.exitCode=1;
}
module.exports={workbook,topics,markdown,main};
