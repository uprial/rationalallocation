// Lists are ordered. A regional or mutual basket is only executable as a whole.
// The early check needs one anchor holding. A finished plan must cover every required slice.
const fundRules={
 US:{
  world:['VT'],local:{DE:'EWG',GB:'EWU',US:'VTI'},
  regional:[['VTI',73],['VXUS',27]],
  mutual:[[['FSKAX',63],['FTIHX',37]],[['SWTSX',63],['SWISX',27],['SFENX',10]]],
  short:{default:['SGOV']},long:{default:['BND','FXNAX','SWAGX']}
 },
 UCITS:{
  world:['VWCE','VWCE_AS','VWRA','VWRP','FWRA','SPYI'],
  local:{DE:'EXS1',FR:'CAC',IT:'IMIB',PL:'SPOL',GB:'VUKE',US:'VUAA',CH:'XSMI'},
  regional:[['VUAA',73],['EXUS',19],['IS3N',8]],mutual:[[['SWGL',90],['SWEM',10]]],
  short:{USD:['IB01'],GBP:['IGLS'],default:['IBCA','IBGS_AS','IBGS','SWB']},
  long:{USD:['AGGU','VAGU'],GBP:['AGBP','VAGS'],CHF:['AGGS','EUNA','AGGH','VAGF'],default:['EUNA','AGGH','VAGF','SWB']}
 }
};
