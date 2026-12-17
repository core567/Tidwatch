// config/env.ts - 后端地址集中配置（全小程序唯一地址来源，禁止在页面硬编码）
//
// 按运行环境自动选择协议与主机：
// 1) develop（开发者工具模拟器 / 真机调试）：HOST 指向后端地址。
//    模拟器：HOST = '127.0.0.1'；真机调试：HOST 填电脑局域网 IP（后端 --host 0.0.0.0）。
//    调试通道不受合法域名约束，允许 http / ws + IP。
// 2) trial / release（体验版 / 正式版）：强制 HTTPS / WSS + PROD_DOMAIN 备案域名
//    （需在小程序后台配置服务器域名）；未配置 PROD_DOMAIN 时直接报错，杜绝明文上线。
//
// 当前以「微信开发者工具」演示为主：HOST 用 127.0.0.1（后端 --host 0.0.0.0 同时覆盖回环与局域网）。
// 真机「真机调试」时改为电脑局域网 IP（如 172.20.10.2），普通扫码预览受测试号域名限制不可用。
const HOST = '127.0.0.1';
const HTTP_PORT = '8000';
// 正式域名（发布体验版/正式版前填写，例：'tidewatch.example.cn'；留空时正式环境启动即报错）
const PROD_DOMAIN = '';

declare const __wxConfig: { envVersion?: 'develop' | 'trial' | 'release' } | undefined;

function isProductionEnv(): boolean {
  const version = typeof __wxConfig !== 'undefined' ? __wxConfig.envVersion : undefined;
  return version === 'trial' || version === 'release';
}

function requireProdDomain(): string {
  if (!PROD_DOMAIN) {
    throw new Error('正式环境必须先在 config/env.ts 配置 PROD_DOMAIN 并在小程序后台配置服务器域名');
  }
  return PROD_DOMAIN;
}

function buildApiBaseUrl(): string {
  if (isProductionEnv()) {
    return `https://${requireProdDomain()}`;
  }
  return `http://${HOST}:${HTTP_PORT}`;
}

function buildWsUrl(): string {
  if (isProductionEnv()) {
    return `wss://${requireProdDomain()}/api/ws`;
  }
  return `ws://${HOST}:${HTTP_PORT}/api/ws`;
}

export const ENV = {
  API_BASE_URL: buildApiBaseUrl(),
  WS_URL: buildWsUrl(),
  REQUEST_TIMEOUT_MS: 10000,
  WS_HEARTBEAT_MS: 25000,
  WS_RECONNECT_MAX_MS: 30000,
} as const;
