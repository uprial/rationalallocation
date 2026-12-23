'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs'),path=require('node:path');
const src=fs.readFileSync(path.resolve(__dirname,'../../src/ui/plan-view.js'),'utf8');
assert(!/22 декабря 2026|December 22, 2026|декабрь 2026 года/.test(src),'Use reference dates from the catalogue');
