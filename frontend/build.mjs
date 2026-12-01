import {mkdir,copyFile,writeFile} from 'node:fs/promises';
const url=new URL(process.env.API_URL);
await mkdir('dist',{recursive:true});
for(const name of ['index.html','style.css','app.js','corridor.js','chat.js']) await copyFile(name,'dist/'+name);
await writeFile('dist/config.js','window.API_URL='+JSON.stringify(url.origin)+';');
