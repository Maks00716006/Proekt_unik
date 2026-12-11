/**
 * Скрипт для Google Таблицы: принимает данные входа с сайта «Соседи»
 * и дописывает строку на лист «Входы».
 * Установка — см. google/README.md
 */
const SHEET_NAME = 'Входы';
const HEADER = ['Дата и время', 'Логин', 'Событие', 'Общежитие', 'Язык', 'Хеш пароля', 'Браузер'];

/** Запусти один раз (кнопка «Выполнить»): создаёт таблицу «Соседи — база» и пишет ссылку в журнал. */
function setup() {
  const ss = SpreadsheetApp.create('Соседи — база');
  PropertiesService.getScriptProperties().setProperty('SHEET_ID', ss.getId());
  getSheet_();
  Logger.log('Таблица готова: ' + ss.getUrl());
}

function getSpreadsheet_() {
  const active = SpreadsheetApp.getActiveSpreadsheet && SpreadsheetApp.getActiveSpreadsheet();
  if (active) return active;
  const id = PropertiesService.getScriptProperties().getProperty('SHEET_ID');
  if (!id) throw new Error('Сначала запусти функцию setup()');
  return SpreadsheetApp.openById(id);
}

function getSheet_() {
  const ss = getSpreadsheet_();
  let sh = ss.getSheetByName(SHEET_NAME);
  if (!sh) sh = ss.insertSheet(SHEET_NAME);
  if (sh.getLastRow() === 0) {
    sh.appendRow(HEADER);
    sh.getRange(1, 1, 1, HEADER.length).setFontWeight('bold').setBackground('#2F6FDE').setFontColor('#FFFFFF');
    sh.setFrozenRows(1);
  }
  return sh;
}

function doPost(e) {
  const lock = LockService.getScriptLock();
  lock.waitLock(10000);
  try {
    const d = JSON.parse(e.postData.contents || '{}');
    const cut = (v, n) => String(v == null ? '' : v).slice(0, n);
    getSheet_().appendRow([
      new Date(),
      cut(d.login, 100), cut(d.event, 20), cut(d.dorm, 30),
      cut(d.lang, 5), cut(d.passHash, 64), cut(d.ua, 200),
    ]);
    return ContentService.createTextOutput('{"ok":true}').setMimeType(ContentService.MimeType.JSON);
  } finally {
    lock.releaseLock();
  }
}

function doGet() {
  return ContentService.createTextOutput('Соседи: скрипт работает');
}
