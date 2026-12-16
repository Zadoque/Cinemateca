import { readdirSync, readFileSync } from 'node:fs'
import { join, basename } from 'node:path'
import ts from 'typescript'
const errors = []
const files = []
function walk(dir) {
  for (const item of readdirSync(dir,{withFileTypes:true})) {
    const path=join(dir,item.name)
    if(item.isDirectory())walk(path)
    else files.push(path)
  }
}
walk('site/src')
for(const file of files) {
  const code=readFileSync(file,'utf8')
  if(file.endsWith('.tsx')) {
    if(!/^[A-Z][A-Za-z0-9]*\.tsx$/.test(basename(file)))errors.push(file+': PascalCase obrigatório')
    if(code.split(/\r?\n/).length-Number(code.endsWith('\n'))>200)errors.push(file+': mais de 200 linhas')
    const ast=ts.createSourceFile(file,code,ts.ScriptTarget.Latest,true,ts.ScriptKind.TSX)
    function visit(node) {
      if(ts.isInterfaceDeclaration(node)||ts.isTypeAliasDeclaration(node))errors.push(file+': tipos devem ficar em types/')
      if(ts.isJsxAttribute(node)&&node.name.getText(ast)==='style')errors.push(file+': estilo inline não permitido')
      ts.forEachChild(node,visit)
    }
    visit(ast)
  } else if(file.endsWith('.ts')) {
    if(!/^[a-z][a-z0-9]*(?:-[a-z0-9]+)*\.ts$/.test(basename(file)))errors.push(file+': kebab-case obrigatório')
    const ast=ts.createSourceFile(file,code,ts.ScriptTarget.Latest,true)
    function visit(node) {
      if((ts.isTypeAliasDeclaration(node)||ts.isInterfaceDeclaration(node))&&!file.includes('/types/'))errors.push(file+': contrato fora de types/')
      ts.forEachChild(node,visit)
    }
    visit(ast)
  } else if(file.endsWith('.css') && code.trim() !== '@import "tailwindcss";\n@source "../";')errors.push(file+': CSS manual não permitido')
}
if(errors.length){console.error(errors.join('\n'));process.exit(1)}
console.log('Arquitetura validada: '+files.filter(f=>f.endsWith('.tsx')).length+' componentes TSX, todos <= 200 linhas')
