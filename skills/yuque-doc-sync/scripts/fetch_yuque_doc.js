// 语雀文档拉取格式化脚本
// 用法: node fetch_yuque_doc.js <语雀文档URL> <输出md路径>
// 依赖: 同目录 node_modules (turndown / turndown-plugin-gfm)，缺失时先执行 npm install
// 认证: ~/.yuque-mcp/cookies.json（由 yuque-cookie-mcp 的 login.js 生成，14 天有效）

const fs = require('fs');
const path = require('path');
const https = require('https');

const SKILL_NODE_MODULES = path.join(__dirname, 'node_modules');
const TurndownService = require(path.join(SKILL_NODE_MODULES, 'turndown'));
const { gfm } = require(path.join(SKILL_NODE_MODULES, 'turndown-plugin-gfm'));

const DOC_URL = process.argv[2];
const OUT_MD = process.argv[3];
if (!DOC_URL || !OUT_MD) {
    console.error('用法: node fetch_yuque_doc.js <语雀文档URL> <输出md路径>');
    process.exit(1);
}

function cookieFile() {
    const home = process.env.HOME || process.env.USERPROFILE;
    if (!home) throw new Error('无法确定用户目录（HOME/USERPROFILE 均未设置）');
    return path.join(home, '.yuque-mcp', 'cookies.json');
}

function loadCookie() {
    const file = cookieFile();
    if (!fs.existsSync(file)) throw new Error('Cookie 文件不存在: ' + file + '，请先运行 yuque-cookie-mcp 的 login.js 登录');
    const data = JSON.parse(fs.readFileSync(file, 'utf-8'));
    if (new Date(data.expiresAt) < new Date()) throw new Error('Cookie 已过期（' + data.expiresAt + '），请重新登录');
    return data.cookies.map(c => `${c.name}=${c.value}`).join('; ');
}

function httpGet(url, headers) {
    return new Promise((resolve, reject) => {
        https.get(url, { headers }, res => {
            if (res.statusCode >= 300 && res.statusCode < 400) {
                res.resume();
                return httpGet(res.headers.location, headers).then(resolve, reject);
            }
            if (res.statusCode !== 200) { res.resume(); return reject(new Error(`HTTP ${res.statusCode}: ${url}`)); }
            const chunks = [];
            res.on('data', c => chunks.push(c));
            res.on('end', () => resolve(Buffer.concat(chunks)));
        }).on('error', reject);
    });
}

(async () => {
    const cookie = loadCookie();
    const headers = { 'Cookie': cookie, 'User-Agent': 'Mozilla/5.0', 'Accept': 'text/html' };
    // /markdown 页面的 appData 中内嵌 doc._cachedContent.body（lake 渲染出的 HTML）
    const page = (await httpGet(DOC_URL.replace(/\/+$/, '') + '/markdown', headers)).toString('utf-8');
    const m = page.match(/window\.appData = JSON\.parse\(decodeURIComponent\("([^"]+)"\)\)/);
    if (!m) throw new Error('未找到 appData（Cookie 失效或文档无权访问）');
    const appData = JSON.parse(decodeURIComponent(m[1]));
    const html = appData.doc && appData.doc._cachedContent && appData.doc._cachedContent.body;
    if (!html) throw new Error('appData 中无文档正文');
    const title = appData.doc.title || '';
    const updatedAt = appData.doc.updated_at || '';

    const turndown = new TurndownService({ headingStyle: 'atx', codeBlockStyle: 'fenced', bulletListMarker: '-' });
    turndown.use(gfm);
    // 语雀表格首行用 <td> 而非 <th>，gfm 识别不出表头，自定义规则：首行一律作表头
    turndown.addRule('yqCell', {
        filter: ['th', 'td'],
        replacement: (content) => ' ' + content.trim().replace(/\n+/g, ' ').replace(/\|/g, '\\|') + ' |'
    });
    turndown.addRule('yqRow', {
        filter: 'tr',
        replacement: (content, node) => {
            let out = '|' + content.trim() + '\n';
            const idx = Array.prototype.indexOf.call(node.parentElement.children, node);
            if (idx === 0) out += '|' + '---|'.repeat(node.children.length) + '\n';
            return out;
        }
    });
    turndown.addRule('yqTable', {
        filter: 'table',
        replacement: (content) => '\n\n' + content.trim() + '\n\n'
    });
    turndown.addRule('yqBr', { filter: 'br', replacement: () => '\n' });
    let md = turndown.turndown(html);

    // 图片本地化：下载到 md 同级的 images/ 目录，链接改为相对路径
    const imgDir = path.join(path.dirname(OUT_MD), 'images');
    if (!fs.existsSync(imgDir)) fs.mkdirSync(imgDir, { recursive: true });
    const urls = [...new Set([...md.matchAll(/https:\/\/cdn\.nlark\.com\/[^\s)"'\\]+/g)].map(x => x[0]))];
    let failed = 0;
    for (const u of urls) {
        const name = decodeURIComponent(u.split('/').pop().split('?')[0]) || `img_${Date.now()}.png`;
        try {
            fs.writeFileSync(path.join(imgDir, name), await httpGet(u, { 'User-Agent': 'Mozilla/5.0' }));
            md = md.split(u).join('images/' + name);
            console.log('img ok:', name);
        } catch (e) {
            failed++;
            console.log('img FAIL:', name, e.message);
        }
    }

    const header = `> 来源：${DOC_URL}\n> 语雀标题：${title}\n> 更新时间：${updatedAt}\n\n`;
    fs.mkdirSync(path.dirname(OUT_MD), { recursive: true });
    fs.writeFileSync(OUT_MD, header + md.trim() + '\n', 'utf-8');
    console.log(`DONE title="${title}" mdLen=${md.length} images=${urls.length} failed=${failed}`);
})().catch(e => { console.error('FAIL', e.message); process.exit(1); });
