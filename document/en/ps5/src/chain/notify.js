//#region Constants
const NOTIFY_TEXT = 'POC, Hi my PS5!';
const PROBE_PATH = '/dev/gc';
const PROBE_EMPTY = 0xdeadbeefdeadbeefn;
const PROBE_BUF_EMPTY = 0xaaaaaaaaaaaaaaaan;
let PROBE_STAGE = 1;
const PROBE_TWO_STAGE = false;
const REQUEST_MAGIC = 0xffffffff;
const REQUEST_TAG = 1;
const REQUEST_MAGIC_OFFSET = 0x10;
const REQUEST_TAG_OFFSET = 0x2c;
const REQUEST_TEXT_OFFSET = 0x2d;
//#endregion
