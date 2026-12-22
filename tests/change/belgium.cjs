'use strict';
const {unavailableEtfs}=require('./support.cjs');
const assert=require('node:assert/strict');
const {profile,date}=require('./support.cjs');
const {build,accessFor,gate,offer,register}=require('./plans.cjs');
const {productEvidence}=require('../../dist/review');
const {listings}=require('../../dist/catalog');
const ids=['VWCE','SPYI','VUAA','EXUS','EXS1','VAGF','VWRP','VWRA','VUKE','IGLS','IBGS','IB01','VAGS','VAGU'];
// R76. The IR veto on IBKR for Belarusian passports must not veto an unrelated account.
for(const pass of ['BY','RU+BY','BY+RU','BY+BE','BE+BY','RU','BE']){
 for(const permit of ['temporary','permanent','none','']){
  const v=profile('BE',pass,{permit,exclusions:['IB']});
  if(!pass.includes('BE')&&!['permanent','temporary'].includes(permit)){
   assert.equal(gate(v,1),'permit');
   continue;
  }
  assert.equal(gate(v,1),'','BE/'+pass+'/'+permit);
  for(const [currency,long,short] of [['EUR','VAGF','IBGS'],['GBP','VAGS','IGLS'],['USD','VAGU','IB01']]){
   for(const until of [4,20]){
    const p=build({...v,currency,until},date);
    assert(p.ready,p.stop);
    assert.deepEqual(p.m.accounts.map(z=>z.key),['LY']);
    const [a]=p.m.accounts;
    assert.equal(a.protection.name,'Lightyear Europe AS');
    assert.equal(a.protection.code,'4.1-1/31');
    assert.equal(a.protection.registry,'https://www.tf.ee/en/investor-protection/list-participants');
    assert.equal(a.rows.find(z=>z.kind==='bonds').id,until===4?short:long);
    assert.equal(a.rows.find(z=>z.kind==='world').id,{EUR:'VWCE',USD:'VWRA',GBP:'VWRP'}[currency]);
    for(const z of a.rows)assert(z.url.includes('lightyear.com/')&&z.proof==='listed');
   }
  }
 }
}
const by=profile('BE','BY'),x=accessFor(by);
assert.deepEqual(x.candidates,['LY']);
for(const patch of [{exclusions:['LY']},{restricted:true},{citizens:['BY','US']},{unavailable:unavailableEtfs},{living:'FR'}])assert(gate({...by,...patch},1));
assert(build({...by,unavailable:['LY-VAGF']},date).m.blocks.some(b=>b.id==='IBGS'));
assert.equal(build({...by,unavailable:['LY-VAGF','LY-IBGS']},date).stop,'bonds');
assert.equal(register.entity('LY','GB'),null);
for(const c of ['GB','CA','US','AU'])assert(!accessFor(profile(c,c)).candidates.includes('LY'));
// R77. Do not equate the primary listing with the execution market, or reuse another share class.
for(const id of ids){
 const f=listings[id],o=offer(by,x,'LY',id);
 const mic=f.venue==='Deutsche Börse Xetra'?'XGAT':'XLON';
 assert.equal(o.executionMic,mic,id);
 assert.equal(o.fund.isin,f.isin);
 for(const patch of [{isin:'IE0000000000'},{ticker:'XXX'},{ccy:'XYZ'},{venue:'NYSE'}]){
  assert.equal(productEvidence('LY',id,{...f,...patch},'BE').proof,'none');
 }
 assert(!offer({...by,unavailable:['LY-'+id]},x,'LY',id));
}
for(const id of ['EUNA','VWCE_AS','IBGS_AS','IBCA','AGGH','VT','BND'])assert(!offer(by,x,'LY',id));
for(const [currency,disabled,backup] of [['GBP','AGBP','VAGS'],['USD','AGGU','VAGU']]){
 const p=build(profile('PL','BY',{currency,unavailable:['T212-'+disabled]}),date);
 assert.equal(p.m.accounts[0].rows.find(r=>r.kind==='bonds').id,backup);
}
console.log('R76–77. Belgian residence, account protection and execution venue',ids.length);
