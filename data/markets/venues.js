const regionalOffers={
 SC:{level:'comparison',ids:["IE00BK5BQT80","IE00BDBRDM35","DE0005933931","IE00BFMXXD54","IE00B14X4Q57","IE0006WW1TQ4","IE00BKM4GZ66","LU0274221281","IE00B3YLTY66","IE00BG47KH54"]},
 ING:{level:'instrument',source:'ingfunds',ids:["IE00BK5BQT80","IE00BDBRDM35","DE0005933931","IE00BFMXXD54","IE00B14X4Q57","IE0006WW1TQ4","IE00BKM4GZ66","LU0274221281","IE00B3YLTY66","IE00BG47KH54"]},
 SEB:{level:'cost',source:'seblist',ids:["IE00BK5BQT80","IE00BDBRDM35","DE0005933931","IE00BFMXXD54","IE0006WW1TQ4","IE00BKM4GZ66","IE00B3YLTY66"]},
 DKB:{level:'savings',source:'dkbsavings',ids:["IE00BK5BQT80","IE00BDBRDM35","IE00B3YLTY66"]}
};
// Additional Xetra lines validated directly with ING. The legacy 10-row snapshot
// remains separate for comparison with the previous provider catalogue.
const ingExtra=['IE000716YHJ7','IE00B4M7GH52','IE00B810Q511'];
const quotePages={
 HAPI:'VT BND SGOV VTI VXUS EWG EWU'.split(' '),
 STK:'VT VTI BND EWG EWU VXUS SGOV'.split(' '),
 HL:["VUKE","AGBP","AGGU","IBGS","IGLS","IB01","SPOL","VWRP"],
 SCH:["VT","VTI","BND","EWG","EWU","VXUS","SGOV"]
};
