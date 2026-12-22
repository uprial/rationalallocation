const sourceByCountry={DE:'de5',ES:'es2',PT:'pt',LT:'lt5',IE:'ie',GB:'uk',CA:'ca2',AU:'au3',US:'us',AE:'ae',PL:'pl',NZ:'nzland',EE:'eesti',RU:'ru1',KZ:'kz2',SG:'sg'};
// Owner-occupier, single home, local currency. Defaults are not legal minima.
// Percentages of purchase price. Closing allowances exclude agent commissions.
const closingCosts={DE:6.5,LT:1,US:3,CA:2,IE:2,AU:4,PT:5,GB:3,ES:8,NZ:1,FR:7,NL:3,RU:1,PL:3};
const borrowing={
 AT:{down:10},BE:{down:10},BG:{down:15,maxYears:30},CY:{down:20},CZ:{down:20},DK:{down:5},
 EE:{down:15,maxYears:30,stressMin:6},FI:{down:5,maxYears:30,source:'fiLTC'},GR:{down:20},
 HR:{down:10,maxYears:30},HU:{down:20},IE:{down:10,floor:10},IS:{down:20},
 LT:{down:15,floor:10,maxYears:30,stressMin:6,source:'ltRLR'},LU:{down:10},LV:{down:10},
 MT:{down:10},NO:{down:10,stressMin:7,stressAdd:3,source:'noLTV'},PL:{down:20},
 PT:{down:10,floor:10},RO:{down:15},SE:{down:10,source:'seLTV'},SI:{down:20},SK:{down:20},
 CA:{down:20,floor:20,stressMin:5.25}
};
