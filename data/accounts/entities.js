 const entities={
  IBIE:eu('Interactive Brokers Ireland Limited','C423427','ICS / ICCL','icclistib','ibie'),
  TCY:eu('Trading 212 Markets Ltd','398/21','ICF','cfirm','tprotect'),
  TDE:eu('Trading 212 EU GmbH','10109603','EdW','edwpdf','tprotect'),
  SWED:eu('Swedbank, AB','LB000298','IID','iidbro','iidlimit'),
  IBUS:sipc('Interactive Brokers LLC','47257','ibprotect'),
  FID:sipc('Fidelity Brokerage Services LLC','23292','fprice'),
  SCH:sipc('Charles Schwab & Co., Inc.','16514','schcust'),
  VBS:sipc('Vanguard Marketing Corporation','21570','vgdisclosure')
 };
 // Exact account-opening country routes. US product set excludes EEA and UK retail.
 const intl={AE:'ae',AU:'au',QA:'qa',CH:'sz'};
 const cy='BG LT HR MT CZ PL EE CY GR RO HU SK IT SI LV'.split(' ');
 const de='DE LU AT NL DK NO FI PT FR ES IS SE IE CH LI'.split(' ');
