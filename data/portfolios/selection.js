// Lists are ordered. A regional or mutual basket is only executable as a whole.
// The early check needs one anchor holding. A finished plan must cover every required slice.
const domesticBonds={EUR:{DE:['X03G','IS0L'],IT:'IS0M',ES:'IS0P',FR:'IFRB',fallback:['EUNH','IBCA','IBGS_AS','IBGS']},
 USD:{fallback:['CBU7','IB01']},GBP:{fallback:['IGLT','IGLS']}};
const fundRules={
 GB:{
  world:['VWRP'],local:{GB:'VUKE',PL:'SPOL'},regional:[],mutual:[[['HLAW',100]]],
  short:{USD:['IB01','HLST'],EUR:['IBGS','HLST'],default:['IGLS','HLST']},long:{USD:['AGGU','HLAG'],default:['AGBP','HLAG']}
 },
 CA:{
  world:[],local:{CA:'VCN'},regional:[['VXC',97],['VCN',3]],mutual:[],
  short:{default:['VSC']},long:{default:['VAB']}
 },
 US:{
  world:['VT'],local:{IN:['FLIN','INDA'],DE:'EWG',GB:'EWU',US:'VTI'},
  regional:[['VTI',73],['VXUS',27]],
  mutual:[[['FSKAX',63],['FTIHX',37]],[['SWTSX',63],['SWISX',27],['SFENX',10]]],
  short:{default:['SGOV']},long:{default:['BND','FXNAX','SWAGX']}
 },
 UCITS:{
  world:['VWCE','VWCE_AS','VWRA','VWRP','FWRA','FWIA','SPYI','VWRA_CH'],
  local:{ES:'CS1',GR:'GRE',AT:'XB4A',NL:'IAEX',AU:'SAUS',CA:'SXR2',DE:'EXS1',FR:'CAC',IT:'IMIB',PL:['SPOL','IBCJ'],GB:['VUKE','VUKE_X'],US:'VUAA',CH:'XSMI'},
  regional:[['VUAA',73],['EXUS',19],['IS3N',8]],mutual:[[['SWGL',90],['SWEM',10]]],
  short:{PLN:['ETFBCASH','IBCA','IBGS_AS','IBGS'],USD:['IB01'],GBP:['IGLS'],CHF:['IBTC','IBCA','IBGS_AS','IBGS','SWB'],default:['IBCA','IBGS_AS','IBGS','SWB']},
  long:{PLN:['ETFBTBSP','ETFBCASH','EUNA','AGGH','VAGF'],SEK:['XACTOBLIG','EUNA','AGGH','VAGF'],USD:['AGGU','VAGU'],GBP:['AGBP','VAGS'],CHF:['VAGX','AGGS','EUNA','AGGH','VAGF'],default:['EUNA','AGGH','VAGF','SWB']}
 }
};
