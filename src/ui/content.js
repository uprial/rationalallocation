let lang='ru';
const t=(ru,en)=>lang==='ru'?ru:en;
const content=()=>({
  print:t('Сохранить в PDF','Save as PDF'),
  disclaimer:t('Образовательный пример. Не является индивидуальной инвестиционной рекомендацией.','For education only. This is not individual investment advice.'),
  method:t('Методика','Methodology'),
  how:t('Как это работает','How it works'),
  sources:t('Источники','Sources'),
  reset:t('Начать заново','Start over'),
  edit:t('Изменить ответы','Edit answers'),
  otherCountry:t('Несколько стран или пока не знаю','Multiple countries or unsure'),
  otherCurrency:t('Несколько валют или пока не знаю','Multiple currencies or unsure')
});
const regions='AD AE AF AG AI AL AM AO AQ AR AS AT AU AW AX AZ BA BB BD BE BF BG BH BI BJ BL BM BN BO BQ BR BS BT BV BW BY BZ CA CC CD CF CG CH CI CK CL CM CN CO CR CU CV CW CX CY CZ DE DJ DK DM DO DZ EC EE EG EH ER ES ET FI FJ FK FM FO FR GA GB GD GE GF GG GH GI GL GM GN GP GQ GR GS GT GU GW GY HK HM HN HR HT HU ID IE IL IM IN IO IQ IR IS IT JE JM JO JP KE KG KH KI KM KN KP KR KW KY KZ LA LB LC LI LK LR LS LT LU LV LY MA MC MD ME MF MG MH MK ML MM MN MO MP MQ MR MS MT MU MV MW MX MY MZ NA NC NE NF NG NI NL NO NP NR NU NZ OM PA PE PF PG PH PK PL PM PN PR PS PT PW PY QA RE RO RS RU RW SA SB SC SD SE SG SH SI SJ SK SL SM SN SO SR SS ST SV SX SY SZ TC TD TF TG TH TJ TK TL TM TN TO TR TT TV TW TZ UA UG US UY UZ VA VC VE VG VI VN VU WF WS XK YE YT ZA ZM ZW'.split(' ');
const european='AT BE BG HR CY CZ DK EE FI FR DE GR HU IE IT LV LT LU MT NL PL PT RO SK SI ES SE IS LI NO'.split(' ');
