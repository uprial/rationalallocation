let lang='ru';
const t=(ru,en)=>lang==='ru'?ru:en;
const content=()=>({
  print:t('Сохранить в PDF','Save as PDF'),
  disclaimer:t('Образовательный пример. Не является индивидуальной инвестиционной рекомендацией.','For education only. This is not individual investment advice.'),
  how:t('Как это работает','How it works'),
  reset:t('Начать заново','Start over'),
  edit:t('Изменить ответы','Edit answers'),
  otherCountry:t('Несколько стран или пока не знаю','Multiple countries or unsure'),
});
