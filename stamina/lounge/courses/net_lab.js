/* Учебная сеть курса «Сети»: узлы, маршруты, ARP, NAT, правила iptables, DNS, DHCP, HTTP и схема.
 *
 * Подключается после web_harness.js и работает там же: на десктопе — в Edge/Chrome без окна,
 * на сайте и в программах GO — в изолированной рамке. Настоящая сеть не используется.
 *
 * Сеть задания (%%page), по строке на узел и на провод:
 *     pc1: 192.168.1.10/24; via 192.168.1.1; dns 10.0.0.53
 *     r1: 192.168.1.1/24, 10.0.0.1/24; forward
 *     srv: 10.0.0.10/24; via 10.0.0.1; tcp 80 nginx; http / 200 Привет
 *     pc1 -- sw1                     (sw… — коммутатор; интерфейсы eth0, eth1… — по порядку проводов)
 * Свойства узла: via, route СЕТЬ via АДРЕС, dns, forward, tcp|udp ПОРТ ИМЯ [АДРЕС], off ИМЯ, http ПУТЬ КОД ТЕКСТ,
 *     cert ИМЯ [expired], zone ИМЯ ТИП ЗНАЧЕНИЕ, upstream, dhcp ОТ-ДО via … dns …, iptables …, down ethN.
 * Команды ученика: «узел$ команда», # — комментарий. В проверках (%%check): assert, net, output, code.
 */
(() => {
  "use strict";
  class Bad extends Error {}
  const RU = { host: "никто не ответил на ARP", noroute: "нет маршрута", drop: "правило DROP", reject: "правило REJECT",
    forward: "узел не пересылает чужие пакеты", ttl: "кончился TTL", closed: "порт закрыт", loop: "пакет ходит по кругу" };

  // -- адреса ------------------------------------------------------------------
  const isIp = (t) => /^\d{1,3}(\.\d{1,3}){3}$/.test(t || "") && t.split(".").every((o) => Number(o) < 256);
  const num = (ip) => ip.split(".").reduce((n, o) => n * 256 + Number(o), 0);
  const str = (n) => [24, 16, 8, 0].map((s) => (n >>> s) & 255).join(".");
  const mask = (p) => (p ? (0xffffffff << (32 - p)) >>> 0 : 0);
  const base = (ip, p) => (num(ip) & mask(p)) >>> 0;
  const inside = (ip, net) => base(ip, net.prefix) === base(net.ip, net.prefix);
  function cidr(text, plain) {
    const [ip, p] = String(text || "").split("/");
    const prefix = p === undefined ? plain : Number(p);
    if (!isIp(ip) || !Number.isInteger(prefix) || prefix < 0 || prefix > 32 || p === "") throw new Bad(`неверный адрес: ${text || "(пусто)"}`);
    return { ip, prefix };
  }

  // -- разбор схемы --------------------------------------------------------------
  function build(text) {
    const nodes = new Map();
    const links = [];
    let macs = 0;
    const get = (name) => {
      if (!nodes.has(name)) {
        nodes.set(name, { name, sw: /^sw/.test(name), ends: [], ifs: [], routes: [], dns: [], forward: false, svcs: [], http: [], cert: null,
          zone: [], upstream: "", cache: [], hosts: [], dhcp: null, rules: { INPUT: [], FORWARD: [], OUTPUT: [] },
          policy: { INPUT: "ACCEPT", FORWARD: "ACCEPT", OUTPUT: "ACCEPT" }, nat: [], arp: new Map(), cap: false });
      }
      return nodes.get(name);
    };
    const iface = (node) => {
      const ifc = { name: `eth${node.ifs.length}`, ip: "", prefix: 0, up: true, end: null, mac: `02:00:00:00:00:${(++macs).toString(16).padStart(2, "0")}` };
      node.ifs.push(ifc);
      return ifc;
    };
    const rows = text.split("\n").map((r) => r.replace(/#.*/, "").trim()).filter(Boolean);
    const specs = [];
    for (const row of rows) {
      const wire = /^(\S+)\s+--\s+(\S+?)(?:\s+vlan\s+(\d+))?$/.exec(row);
      if (wire) links.push(wire);
      else {
        const m = /^([\w-]+):\s*(.*)$/.exec(row);
        if (!m) throw new Bad(`непонятная строка схемы: ${row}`);
        get(m[1]);
        specs.push([m[1], m[2].split(";").map((s) => s.trim())]);
      }
    }
    const wires = links.map(([, a, b, vid]) => {
      const ends = [a, b].map((name) => {
        const node = get(name);
        const end = { node, ifc: node.sw ? null : iface(node), vid: Number(vid || 1), trunk: false, peer: null };
        if (end.ifc) end.ifc.end = end;
        node.ends.push(end);
        return end;
      });
      [ends[0].peer, ends[1].peer] = [ends[1], ends[0]];
      if (ends[0].node.sw && ends[1].node.sw) ends[0].trunk = ends[1].trunk = true;
      return ends;
    });
    const lab = { nodes, wires, log: [], port: 40000, trips: [], ran: [], lines: [] };
    for (const [name, [addrs, ...options]] of specs) {
      const node = get(name);
      addrs.split(",").map((s) => s.trim()).forEach((a, n) => {
        const ifc = node.ifs[n] || iface(node);
        if (a && a !== "-") Object.assign(ifc, cidr(a));
      });
      for (const option of options.filter(Boolean)) setup(lab, node, option);
    }
    return lab;
  }

  function setup(lab, node, option) {
    const [key, ...w] = option.split(/\s+/);
    if (key === "via") node.routes.push({ ip: "0.0.0.0", prefix: 0, via: w[0] });
    else if (key === "route") node.routes.push({ ...cidr(w[0]), via: w[2] });
    else if (key === "dns") node.dns.push(w[0]);
    else if (key === "forward") node.forward = true;
    else if (key === "tcp" || key === "udp") node.svcs.push({ proto: key, port: Number(w[0]), name: w[1], bind: w[2] || "0.0.0.0", up: true });
    else if (key === "off") node.svcs.filter((s) => s.name === w[0]).forEach((s) => { s.up = false; });
    else if (key === "http") node.http.push({ path: w[0], code: Number(w[1]), text: w.slice(2).join(" ") });
    else if (key === "cert") node.cert = { name: w[0], expired: w[1] === "expired" };
    else if (key === "zone") {
      node.zone.push({ name: w[0], type: w[1], value: w.slice(2).join(" ") });
      if (!node.svcs.some((s) => s.port === 53)) node.svcs.push({ proto: "udp", port: 53, name: "named", bind: "0.0.0.0", up: true });
    } else if (key === "upstream") {
      node.upstream = w[0];
      if (!node.svcs.some((s) => s.port === 53)) node.svcs.push({ proto: "udp", port: 53, name: "named", bind: "0.0.0.0", up: true });
    } else if (key === "dhcp") {
      const [from, to] = w[0].split("-");
      const arg = (k) => (w.includes(k) ? w[w.indexOf(k) + 1] : "");
      node.dhcp = { from: num(from), to: num(to), prefix: Number(arg("mask") || 24), via: arg("via"), dns: arg("dns"), given: new Map() };
    } else if (key === "iptables") iptables(node, w);
    else if (key === "down") node.ifs.find((i) => i.name === w[0]).up = false;
    else throw new Bad(`непонятное свойство узла ${node.name}: ${option}`);
  }

  // -- канальный уровень: кого видно через коммутаторы -----------------------------
  function segment(ifc) {
    const out = [];
    const seen = new Set();
    const walk = (end, vid, path) => {
      const far = end.peer;
      const way = [...path, far.node.name];
      if (!far.node.sw) {
        if (far.ifc.up) out.push({ node: far.node, ifc: far.ifc, way });
        return;
      }
      if (seen.has(far.node)) return;
      seen.add(far.node);
      const v = far.trunk ? vid : far.vid;
      for (const e of far.node.ends) if (e !== far && (e.trunk || e.vid === v)) walk(e, v, way);
    };
    if (ifc.up && ifc.end) walk(ifc.end, 1, []);
    return out;
  }

  // -- сетевой уровень --------------------------------------------------------------
  const own = (node, ip) => ip.startsWith("127.") || node.ifs.some((i) => i.ip === ip);
  const mine = (node) => node.ifs.find((i) => i.ip && i.up)?.ip || "";

  /** Самый длинный подходящий префикс; прямое подключение — тоже маршрут. */
  function route(node, dst) {
    const rows = [];
    for (const ifc of node.ifs) if (ifc.ip && ifc.up && inside(dst, ifc)) rows.push({ ifc, via: "", prefix: ifc.prefix });
    for (const r of node.routes) {
      const ifc = node.ifs.find((i) => i.ip && i.up && inside(r.via, i));
      if (ifc && inside(dst, r)) rows.push({ ifc, via: r.via, prefix: r.prefix });
    }
    return rows.sort((a, b) => b.prefix - a.prefix || (a.via ? 1 : 0) - (b.via ? 1 : 0))[0] || null;
  }

  const say = (lab, text) => lab.log.push(text);
  function seen(lab, node, ifc, text) {
    if (node.cap) say(lab, `  [${node.name} ${ifc.name}] ${text}`);
  }
  const describe = (p) => (p.proto === "icmp"
    ? `IP ${p.src} > ${p.dst}: ICMP ${p.flag}, ttl ${p.ttl}`
    : `IP ${p.src}.${p.sport} > ${p.dst}.${p.dport}: ${p.proto.toUpperCase()} ${p.flag}, ttl ${p.ttl}`);

  function verdict(node, chain, p, inIf, outIf) {
    const state = p.error ? "RELATED" : p.reply || p.old ? "ESTABLISHED" : "NEW";
    const hit = node.rules[chain].find((r) => (!r.proto || r.proto === p.proto) && (!r.dport || (!p.error && r.dport === p.dport))
      && (!r.sport || r.sport === p.sport) && (!r.src || inside(p.src, r.src)) && (!r.dst || inside(p.dst, r.dst))
      && (!r.in || r.in === inIf?.name) && (!r.out || r.out === outIf?.name) && (!r.state || r.state.includes(state)));
    return hit ? hit.act : node.policy[chain];
  }

  /** Провести пакет от узла до получателя. Возвращает {ok, node} или {ok: false, why, at}. */
  function carry(lab, start, p) {
    let node = start, inIf = null;
    const way = [start.name];
    const stop = (why, extra) => ({ ok: false, why, at: node, way, first: node === start && !inIf, from: inIf?.ip || mine(node), ...extra });
    for (let n = 0; n < 40; n += 1) {
      if (inIf) translate(node, p);
      if (own(node, p.dst)) {
        const act = inIf ? verdict(node, "INPUT", p, inIf) : "ACCEPT";
        return act === "ACCEPT" ? { ok: true, node, way } : stop(act === "DROP" ? "drop" : "reject");
      }
      if (inIf && !node.forward) return stop("forward");
      if (inIf) p.ttl -= 1;
      if (p.ttl < 1) return stop("ttl");
      const r = route(node, p.dst);
      if (!r) return stop("noroute");
      p.src ||= r.ifc.ip;
      const act = verdict(node, inIf ? "FORWARD" : "OUTPUT", p, inIf, r.ifc);
      if (act !== "ACCEPT") return stop(act === "DROP" ? "drop" : "reject");
      masquerade(node, p, r.ifc);
      const hop = r.via || p.dst;
      const near = segment(r.ifc);
      const peer = near.find((x) => x.ifc.ip === hop);
      if (!node.arp.has(hop) || !peer) {
        const ask = `ARP who-has ${hop} tell ${r.ifc.ip}`;
        seen(lab, node, r.ifc, ask);
        for (const x of near) seen(lab, x.node, x.ifc, ask);
        if (!peer) return stop("host");
        const reply = `ARP ${hop} is-at ${peer.ifc.mac}`;
        seen(lab, peer.node, peer.ifc, reply);
        seen(lab, node, r.ifc, reply);
        node.arp.set(hop, { mac: peer.ifc.mac, dev: r.ifc.name });
        peer.node.arp.set(r.ifc.ip, { mac: r.ifc.mac, dev: peer.ifc.name });
      }
      seen(lab, node, r.ifc, describe(p));
      way.push(...peer.way);
      node = peer.node;
      inIf = peer.ifc;
      seen(lab, node, inIf, describe(p));
    }
    return stop("loop");
  }

  // -- NAT: у соединения записано, какой узел что подменил ---------------------------
  function translate(node, p) {
    if (p.reply) {
      for (const n of p.conn.nats) {
        if (n.node !== node) continue;
        if (n.kind === "src" && p.dst === n.now) p.dst = n.was;
        if (n.kind === "dst" && p.src === n.now) { p.src = n.was; p.sport = n.port; }
      }
      return;
    }
    const r = node.nat.find((x) => x.act === "DNAT" && x.proto === p.proto && x.dport === p.dport && own(node, p.dst));
    if (!r) return;
    p.conn.nats.push({ node, kind: "dst", was: p.dst, port: p.dport, now: r.to });
    p.dst = r.to;
    p.dport = r.port || p.dport;
  }
  function masquerade(node, p, out) {
    if (p.reply || !node.nat.some((r) => r.act === "MASQUERADE" && (!r.out || r.out === out.name) && (!r.src || inside(p.src, r.src)))) return;
    if (p.src === out.ip) return;
    p.conn.nats.push({ node, kind: "src", was: p.src, now: out.ip });
    p.src = out.ip;
  }

  /** Запрос и ответ. status: open, refused, timeout, unreachable, noroute, ttl. */
  function exchange(lab, node, dst, proto, port = 0, ttl = 64) {
    const conn = { nats: [] };
    const word = { icmp: ["echo request", "echo reply"], tcp: ["SYN", "SYN-ACK"], udp: ["запрос", "ответ"] }[proto];
    const p = { src: "", dst, proto, dport: port, sport: proto === "icmp" ? 0 : (lab.port += 1), ttl, conn, flag: word[0] };
    if (dst.startsWith("127.")) p.src = "127.0.0.1";
    const go = carry(lab, node, p);
    const note = (ok, why, at) => lab.trips.push({ from: node.name, dst, proto, port, way: go.way, ok, why, at: at?.name || "" });
    const back = (from, flag, error) => {
      const r = { src: error ? go.from : p.dst, dst: p.src, proto: error ? "icmp" : proto, dport: p.sport, sport: p.dport, ttl: 64, reply: true, error, conn, flag };
      return { ...carry(lab, from, r), ttl: r.ttl, src: r.src };
    };
    if (!go.ok) {
      note(false, go.why, go.at);
      if (go.first) return { status: go.why === "noroute" ? "noroute" : go.why === "host" ? "unreachable" : go.why === "reject" ? "refused" : "timeout", from: go.from, why: go.why };
      if (go.why === "drop" || go.why === "forward" || go.why === "loop") return { status: "timeout", why: go.why };
      const flag = go.why === "ttl" ? "time exceeded" : go.why === "reject" ? "port unreachable" : `${go.why === "noroute" ? "net" : "host"} unreachable`;
      const err = back(go.at, flag, true);
      if (!err.ok || err.node !== node) return { status: "timeout", why: go.why };
      return { status: go.why === "ttl" ? "ttl" : go.why === "reject" ? "refused" : "unreachable", from: err.src, why: go.why };
    }
    const svc = proto === "icmp" ? null
      : go.node.svcs.find((s) => s.up && s.proto === proto && s.port === p.dport && (s.bind === "0.0.0.0" || s.bind === p.dst || (go.node === node && s.bind.startsWith("127."))));
    const closed = proto !== "icmp" && !svc;
    const res = back(go.node, closed ? (proto === "tcp" ? "RST" : "port unreachable") : word[1], false);
    if (!res.ok || res.node !== node) {
      note(false, `ответ не вернулся: ${RU[res.why] || "потерян"}`, res.at || go.node);
      return { status: "timeout", why: "back" };
    }
    if (closed) {
      note(false, "closed", go.node);
      return { status: "refused", from: res.src, why: "closed" };
    }
    note(true, "", go.node);
    if (proto === "tcp") carry(lab, node, { ...p, src: "", dst, dport: port, ttl: 64, old: true, conn: { nats: [] }, flag: "ACK" });
    return { status: "open", from: res.src, ttl: res.ttl, at: go.node, svc, src: p.src };
  }

  // -- имена ------------------------------------------------------------------------
  function lookup(lab, server, name, type, deep = 0) {
    const all = [...server.zone, ...server.cache].filter((z) => z.name === name || (z.name.startsWith("*.") && name.endsWith(z.name.slice(1))));
    const direct = all.filter((z) => z.type === type);
    if (direct.length) return direct;
    const alias = all.find((z) => z.type === "CNAME");
    if (alias && type !== "CNAME" && deep < 5) return [alias, ...lookup(lab, server, alias.value, type, deep + 1)];
    if (all.length || !server.upstream || deep > 4) return [];
    const up = exchange(lab, server, server.upstream, "udp", 53);
    if (up.status !== "open") return [];
    const found = lookup(lab, up.at, name, type, deep + 1);
    server.cache.push(...found.map((z) => ({ ...z, cached: true })));
    return found;
  }
  function query(lab, node, name, type = "A", at = "") {
    const list = at ? [at] : node.dns;
    if (!list.length) return { error: "no servers", rows: [] };
    for (const server of list) {
      const ip = isIp(server) ? server : resolve(lab, node, server);
      const res = ip ? exchange(lab, node, ip, "udp", 53) : { status: "timeout" };
      if (res.status === "open") return { server: ip, rows: lookup(lab, res.at, name.toLowerCase().replace(/\.$/, ""), type) };
    }
    return { error: "timeout", rows: [] };
  }
  function resolve(lab, node, name) {
    if (isIp(name)) return name;
    if (name === "localhost") return "127.0.0.1";
    const local = node.hosts.find((h) => h.name === name);
    if (local) return local.ip;
    return query(lab, node, name).rows.find((z) => z.type === "A")?.value || "";
  }

  // -- iptables -----------------------------------------------------------------------
  function iptables(node, words) {
    const w = [...words];
    const take = (...flags) => {
      const n = w.findIndex((x) => flags.includes(x));
      return n < 0 ? "" : w.splice(n, 2)[1] || "";
    };
    const table = take("-t", "--table") || "filter";
    if (!["filter", "nat"].includes(table)) throw new Bad(`iptables: нет таблицы ${table}`);
    if (w[0] === "-L" || w[0] === "-S" || !w.length) return listRules(node, table);
    if (w[0] === "-F") {
      if (table === "nat") node.nat = [];
      else for (const c of Object.keys(node.rules)) if (!w[1] || w[1] === c) node.rules[c] = [];
      return "";
    }
    if (w[0] === "-P") {
      if (!node.policy[w[1]] || !["ACCEPT", "DROP"].includes(w[2])) throw new Bad("iptables: нужно -P INPUT|FORWARD|OUTPUT ACCEPT|DROP");
      node.policy[w[1]] = w[2];
      return "";
    }
    const op = ["-A", "-I", "-D"].find((x) => w[0] === x);
    if (!op) throw new Bad("iptables: ожидаются -A, -I, -D, -P, -F или -L");
    const chain = w[1];
    w.splice(0, 2);
    if (op === "-D" && /^\d+$/.test(w[0] || "")) {
      const rows = table === "nat" ? node.nat : node.rules[chain] || [];
      if (!rows[w[0] - 1]) throw new Bad("iptables: нет правила с таким номером");
      rows.splice(w[0] - 1, 1);
      return "";
    }
    const rule = { text: `-A ${chain} ${w.join(" ")}`, act: take("-j", "--jump"), proto: take("-p", "--protocol") };
    for (const [key, ...flags] of [["dport", "--dport"], ["sport", "--sport"]]) {
      const v = take(...flags);
      if (v && !/^\d+$/.test(v)) throw new Bad(`iptables: порт ${v} не число`);
      if (v && !["tcp", "udp"].includes(rule.proto)) throw new Bad(`iptables: для ${flags[0]} нужен -p tcp или -p udp`);
      if (v) rule[key] = Number(v);
    }
    for (const [key, ...flags] of [["src", "-s", "--source"], ["dst", "-d", "--destination"]]) {
      const v = take(...flags);
      if (v) rule[key] = cidr(v, 32);
    }
    rule.in = take("-i", "--in-interface");
    rule.out = take("-o", "--out-interface");
    take("-m", "--match");
    const state = take("--ctstate", "--state");
    if (state) rule.state = state.split(",");
    const to = take("--to-destination", "--to");
    if (w.length) throw new Bad(`iptables: непонятно «${w.join(" ")}»`);
    let rows;
    if (table === "nat") {
      const ok = (chain === "POSTROUTING" && rule.act === "MASQUERADE") || (chain === "PREROUTING" && rule.act === "DNAT" && to);
      if (!ok) throw new Bad("iptables: в учебной сети есть POSTROUTING … MASQUERADE и PREROUTING … DNAT --to-destination");
      if (rule.act === "DNAT") {
        const [ip, port] = to.split(":");
        Object.assign(rule, { to: cidr(ip, 32).ip, port: Number(port || 0) });
        if (!rule.dport) throw new Bad("iptables: для DNAT укажи -p tcp --dport ПОРТ");
      }
      rows = node.nat;
    } else {
      if (!node.rules[chain]) throw new Bad(`iptables: нет цепочки ${chain || "(пусто)"}`);
      if (!["ACCEPT", "DROP", "REJECT"].includes(rule.act)) throw new Bad("iptables: действие -j — ACCEPT, DROP или REJECT");
      rows = node.rules[chain];
    }
    if (op === "-D") {
      const n = rows.findIndex((r) => r.text === rule.text);
      if (n < 0) throw new Bad("iptables: такого правила нет");
      rows.splice(n, 1);
    } else if (op === "-I") rows.unshift(rule);
    else rows.push(rule);
    return "";
  }
  function listRules(node, table) {
    if (table === "nat") return node.nat.map((r) => r.text).join("\n") || "(правил нет)";
    return Object.keys(node.rules).map((c) => [`Chain ${c} (policy ${node.policy[c]})`, ...node.rules[c].map((r, i) => `  ${i + 1}  ${r.text}`)].join("\n")).join("\n");
  }

  // -- команды --------------------------------------------------------------------------
  const HTTP = { 200: "OK", 201: "Created", 204: "No Content", 301: "Moved Permanently", 302: "Found", 304: "Not Modified", 400: "Bad Request",
    401: "Unauthorized", 403: "Forbidden", 404: "Not Found", 429: "Too Many Requests", 500: "Internal Server Error", 502: "Bad Gateway", 503: "Service Unavailable" };

  function fetchUrl(lab, node, raw, { head = false, verbose = false, follow = false, insecure = false } = {}, hops = 0) {
    const m = /^(?:(https?):\/\/)?([^/:]+)(?::(\d+))?(\/.*)?$/.exec(raw || "");
    if (!m) throw new Bad("curl: нужен адрес, например http://10.0.0.10/");
    const [, scheme = "http", name, p, path = "/"] = m;
    const port = Number(p || (scheme === "https" ? 443 : 80));
    const out = [];
    const v = (text) => verbose && out.push(text);
    const ip = resolve(lab, node, name);
    if (!ip) return { out: [`curl: (6) Could not resolve host: ${name}`], code: 0 };
    if (ip !== name) v(`* DNS: ${name} → ${ip}`);
    const res = exchange(lab, node, ip, "tcp", port);
    if (res.status !== "open") {
      const why = { refused: "(7) Failed to connect: Connection refused", timeout: "(28) Connection timed out", noroute: "(7) Network is unreachable", unreachable: "(7) No route to host" }[res.status];
      return { out: [...out, `curl: ${why}`], code: 0 };
    }
    v(`* TCP: SYN → SYN-ACK → ACK, соединение с ${ip}:${port}`);
    if (scheme === "https") {
      const c = res.at.cert;
      if (!c) return { out: [...out, "curl: (35) TLS: сервер не говорит на TLS"], code: 0 };
      const fits = c.name === name || (c.name.startsWith("*.") && name.split(".").slice(1).join(".") === c.name.slice(2));
      v(`* TLS: ClientHello (SNI ${name}) → сертификат ${c.name}${c.expired ? " (истёк)" : ""}`);
      if (!insecure && (c.expired || !fits)) {
        return { out: [...out, `curl: (60) SSL: ${c.expired ? "certificate has expired" : `certificate name '${c.name}' does not match '${name}'`}`], code: 0 };
      }
      v("* TLS: ключи согласованы, дальше всё зашифровано");
    }
    v(`> GET ${path} HTTP/1.1`);
    v(`> Host: ${name}`);
    const page = res.at.http.find((h) => h.path === path) || (res.at.http.length ? { code: 404, text: "нет такой страницы" } : { code: 200, text: `Здесь ${res.svc.name} на ${res.at.name}` });
    const moved = page.code === 301 || page.code === 302;
    if (head || verbose) {
      out.push(`${verbose ? "< " : ""}HTTP/1.1 ${page.code} ${HTTP[page.code] || ""}`.trimEnd());
      if (moved) out.push(`${verbose ? "< " : ""}Location: ${page.text}`);
      out.push(`${verbose ? "< " : ""}Server: ${res.svc.name}`);
    }
    if (moved && follow && hops < 5) {
      const next = /^https?:/.test(page.text) ? page.text : `${scheme}://${name}${p ? `:${p}` : ""}${page.text}`;
      const rest = fetchUrl(lab, node, next, { head, verbose, follow, insecure }, hops + 1);
      return { out: [...out, ...rest.out], code: rest.code };
    }
    if (!head && !moved && page.code !== 204) out.push(page.text);
    return { out, code: page.code };
  }

  function lease(lab, node, dev) {
    const ifc = node.ifs.find((i) => i.name === (dev || "eth0"));
    if (!ifc) throw new Bad(`dhclient: нет интерфейса ${dev}`);
    const out = [`DHCPDISCOVER на ${ifc.name}: «есть тут сервер DHCP?» → 255.255.255.255`];
    const found = segment(ifc).find((x) => x.node.dhcp && x.node.svcs.every((s) => s.name !== "dhcpd" || s.up));
    if (!found) return [...out, "Ответа нет: в этом сегменте нет сервера DHCP."].join("\n");
    const d = found.node.dhcp;
    const busy = new Set([...lab.nodes.values()].flatMap((n) => n.ifs.map((i) => i.ip)));
    let ip = d.given.get(ifc.mac) || "";
    for (let n = d.from; !ip && n <= d.to; n += 1) if (!busy.has(str(n))) ip = str(n);
    if (!ip) return [...out, "Ответа нет: свободные адреса кончились."].join("\n");
    d.given.set(ifc.mac, ip);
    Object.assign(ifc, { ip, prefix: d.prefix });
    node.routes = node.routes.filter((r) => r.prefix);
    if (d.via) node.routes.push({ ip: "0.0.0.0", prefix: 0, via: d.via });
    if (d.dns) node.dns = [d.dns];
    return [...out, `DHCPOFFER от ${found.ifc.ip}: ${ip}`, `DHCPREQUEST: беру ${ip}`,
      `DHCPACK: ${ip}/${d.prefix}${d.via ? `, шлюз ${d.via}` : ""}${d.dns ? `, DNS ${d.dns}` : ""}`].join("\n");
  }

  const dev = (node, name) => node.ifs.find((i) => i.name === name) || (() => { throw new Bad(`нет интерфейса ${name || "(не указан)"}: есть ${node.ifs.map((i) => i.name).join(", ")}`); })();
  const target = (lab, node, name, tool) => {
    if (!name) throw new Bad(`${tool}: укажи адрес или имя`);
    return resolve(lab, node, name);
  };

  function ip(lab, node, [what = "", ...w]) {
    if (/^a(ddr(ess)?)?$/.test(what)) {
      if (w[0] === "add" || w[0] === "del") {
        const ifc = dev(node, w[w.indexOf("dev") + 1]);
        const a = cidr(w[1]);
        if (w[0] === "add" && ifc.ip) throw new Bad(`на ${ifc.name} уже есть ${ifc.ip}/${ifc.prefix}: сначала ip addr del`);
        if (w[0] === "del" && (ifc.ip !== a.ip || ifc.prefix !== a.prefix)) throw new Bad(`на ${ifc.name} нет адреса ${w[1]}`);
        Object.assign(ifc, w[0] === "add" ? a : { ip: "", prefix: 0 });
        return "";
      }
      return ["lo: inet 127.0.0.1/8", ...node.ifs.map((i) => `${i.name}: <${i.up ? "UP" : "DOWN"}> link/ether ${i.mac}${i.ip ? `\n    inet ${i.ip}/${i.prefix}` : ""}`)].join("\n");
    }
    if (/^l(ink)?$/.test(what)) {
      if (w[0] !== "set") return node.ifs.map((i) => `${i.name}: <${i.up ? "UP" : "DOWN"}> link/ether ${i.mac}`).join("\n");
      if (!["up", "down"].includes(w.at(-1))) throw new Bad("ip link set: в конце up или down");
      dev(node, w[1] === "dev" ? w[2] : w[1]).up = w.at(-1) === "up";
      return "";
    }
    if (/^r(oute)?$/.test(what)) {
      if (w[0] === "add" || w[0] === "del" || w[0] === "delete" || w[0] === "replace") {
        const net = w[1] === "default" ? { ip: "0.0.0.0", prefix: 0 } : cidr(w[1], 32);
        if (net.prefix && base(net.ip, net.prefix) !== num(net.ip)) throw new Bad(`${w[1]} — адрес узла, а не сети: сеть здесь ${str(base(net.ip, net.prefix))}/${net.prefix}`);
        const same = (r) => r.prefix === net.prefix && base(r.ip, r.prefix) === base(net.ip, net.prefix);
        if (w[0].startsWith("del")) {
          if (!node.routes.some(same)) throw new Bad("RTNETLINK answers: No such process (такого маршрута нет)");
          node.routes = node.routes.filter((r) => !same(r));
          return "";
        }
        const via = w[w.indexOf("via") + 1];
        if (!w.includes("via") || !isIp(via)) throw new Bad("ip route add СЕТЬ via АДРЕС_СОСЕДА");
        if (!node.ifs.some((i) => i.ip && i.up && inside(via, i))) throw new Bad(`Nexthop has invalid gateway: ${via} не в одной сети с этим узлом`);
        if (w[0] === "replace") node.routes = node.routes.filter((r) => !same(r));
        else if (node.routes.some(same)) throw new Bad("RTNETLINK answers: File exists (маршрут уже есть)");
        node.routes.push({ ...net, via });
        return "";
      }
      if (w[0] === "get") {
        const r = route(node, cidr(w[1], 32).ip);
        return r ? `${w[1]}${r.via ? ` via ${r.via}` : ""} dev ${r.ifc.name} src ${r.ifc.ip}` : "RTNETLINK answers: Network is unreachable";
      }
      return [...node.routes.map((r) => `${r.prefix ? `${r.ip}/${r.prefix}` : "default"} via ${r.via}`),
        ...node.ifs.filter((i) => i.ip && i.up).map((i) => `${str(base(i.ip, i.prefix))}/${i.prefix} dev ${i.name} src ${i.ip}`)].join("\n") || "(маршрутов нет)";
    }
    if (/^n(eigh(bou?r)?)?$/.test(what)) return [...node.arp].map(([a, x]) => `${a} dev ${x.dev} lladdr ${x.mac} REACHABLE`).join("\n") || "(таблица пуста)";
    throw new Bad("ip: есть addr, link, route и neigh");
  }

  const COMMANDS = {
    ip,
    ping(lab, node, w) {
      const name = w.filter((x, i) => !x.startsWith("-") && !/^-[cWi]$/.test(w[i - 1] || "")).at(-1);
      const dst = target(lab, node, name, "ping");
      if (!dst) return `ping: ${name}: Name or service not known`;
      const r = exchange(lab, node, dst, "icmp");
      if (r.status === "noroute") return "ping: connect: Network is unreachable";
      const line = r.status === "open" ? `64 bytes from ${r.from}: icmp_seq=1 ttl=${r.ttl}`
        : r.status === "timeout" ? "" : `From ${r.from}: ${{ ttl: "Time to live exceeded", refused: "Destination Port Unreachable" }[r.status] || (r.why === "noroute" ? "Destination Net Unreachable" : "Destination Host Unreachable")}`;
      const ok = r.status === "open";
      return [`PING ${name}${name === dst ? "" : ` (${dst})`}`, line, `1 packets transmitted, ${ok ? 1 : 0} received, ${ok ? 0 : 100}% packet loss`].filter(Boolean).join("\n");
    },
    traceroute(lab, node, w) {
      const name = w.filter((x) => !x.startsWith("-")).at(-1);
      const dst = target(lab, node, name, "traceroute");
      if (!dst) return `traceroute: ${name}: Name or service not known`;
      const out = [`traceroute to ${name}${name === dst ? "" : ` (${dst})`}`];
      for (let ttl = 1, lost = 0; ttl <= 12 && lost < 3; ttl += 1) {
        const r = exchange(lab, node, dst, "icmp", 0, ttl);
        if (r.status === "noroute") return `traceroute: Network is unreachable`;
        out.push(` ${ttl}  ${r.status === "timeout" ? "*" : r.from}${r.status === "unreachable" ? "  !H" : ""}`);
        lost = r.status === "timeout" ? lost + 1 : 0;
        if (r.status === "open" || r.status === "unreachable") break;
      }
      return out.join("\n");
    },
    dig(lab, node, w) {
      const at = (w.find((x) => x.startsWith("@")) || "").slice(1);
      const words = w.filter((x) => !/^[@+-]/.test(x));
      const type = (words.find((x) => /^(A|AAAA|CNAME|MX|TXT|NS)$/i.test(x)) || "A").toUpperCase();
      const name = words.find((x) => x.toUpperCase() !== type);
      if (!name) throw new Bad("dig: укажи имя, например dig shop.star");
      const r = query(lab, node, name, type, at);
      if (r.error) return r.error === "no servers" ? ";; в /etc/resolv.conf нет ни одного сервера DNS" : ";; communications error: timed out, no servers could be reached";
      return [`;; status: ${r.rows.length ? "NOERROR" : "NXDOMAIN"}, SERVER: ${r.server}`, ...r.rows.map((z) => `${z.name}.  ${z.type}  ${z.value}${z.cached ? "   ; из кеша" : ""}`)].join("\n");
    },
    curl(lab, node, w) {
      const flags = w.filter((x) => x.startsWith("-") && !x.startsWith("--")).join("");
      const url = w.find((x) => !x.startsWith("-"));
      return fetchUrl(lab, node, url, { head: flags.includes("I"), verbose: flags.includes("v"), follow: flags.includes("L"), insecure: flags.includes("k") }).out.join("\n");
    },
    nc(lab, node, w) {
      const [name, port] = w.filter((x) => !x.startsWith("-"));
      if (!/^\d+$/.test(port || "")) throw new Bad("nc: nc -zv АДРЕС ПОРТ");
      const dst = target(lab, node, name, "nc");
      if (!dst) return `nc: ${name}: Name or service not known`;
      const r = exchange(lab, node, dst, w.some((x) => /^-\w*u/.test(x)) ? "udp" : "tcp", Number(port));
      return r.status === "open" ? `Connection to ${name} ${port} port [${r.svc.name}] succeeded!`
        : `nc: connect to ${name} port ${port} failed: ${{ refused: "Connection refused", timeout: "Connection timed out", noroute: "Network is unreachable" }[r.status] || "No route to host"}`;
    },
    ss: (_lab, node) => ["State   Local Address:Port   Process", ...node.svcs.filter((s) => s.up).map((s) => `${s.proto === "tcp" ? "LISTEN" : "UNCONN"}  ${s.bind}:${s.port}   ${s.name}`)].join("\n"),
    systemctl(_lab, node, [act, name]) {
      const list = node.svcs.filter((s) => s.name === String(name || "").replace(/\.service$/, ""));
      if (!list.length) throw new Bad(`systemctl: на ${node.name} нет службы ${name || "(не указана)"}`);
      if (act === "status") return `${name}: ${list[0].up ? "active (running)" : "inactive (dead)"}`;
      if (!["start", "stop", "restart"].includes(act)) throw new Bad("systemctl: start, stop, restart или status");
      for (const s of list) s.up = act !== "stop";
      return "";
    },
    iptables: (_lab, node, w) => iptables(node, w),
    sysctl(_lab, node, w) {
      const m = /net\.ipv4\.ip_forward(?:\s*=\s*([01]))?/.exec(w.join(" "));
      if (!m) throw new Bad("sysctl: в учебной сети есть только net.ipv4.ip_forward");
      if (m[1]) node.forward = m[1] === "1";
      return `net.ipv4.ip_forward = ${node.forward ? 1 : 0}`;
    },
    dhclient: (lab, node, w) => lease(lab, node, w.find((x) => !x.startsWith("-"))),
    tcpdump(_lab, node) {
      node.cap = true;
      return `(${node.name}: пакеты, которые проходят через узел, видны ниже)`;
    },
    ipcalc(_lab, _node, [text]) {
      const a = cidr(text);
      const net = base(a.ip, a.prefix);
      const last = (net | ~mask(a.prefix)) >>> 0;
      const hosts = a.prefix > 30 ? 2 ** (32 - a.prefix) : 2 ** (32 - a.prefix) - 2;
      return [`Address:   ${a.ip}`, `Netmask:   ${str(mask(a.prefix))} = ${a.prefix}`, `Network:   ${str(net)}/${a.prefix}`,
        ...(a.prefix > 30 ? [] : [`HostMin:   ${str(net + 1)}`, `HostMax:   ${str(last - 1)}`, `Broadcast: ${str(last)}`]), `Hosts:     ${hosts}`].join("\n");
    },
    bridge(_lab, node, w) {
      if (!node.sw) throw new Bad("bridge: эта команда — для коммутатора (sw…)");
      if (w[0] === "vlan" && w[1] === "add") {
        const end = node.ends.find((e) => e.peer.node.name === w[w.indexOf("dev") + 1]);
        const vid = Number(w[w.indexOf("vid") + 1]);
        if (!end || !w.includes("dev")) throw new Bad(`bridge: порты названы по соседям: ${node.ends.map((e) => e.peer.node.name).join(", ")}`);
        if (!w.includes("vid") || !Number.isInteger(vid) || vid < 1 || vid > 4094) throw new Bad("bridge: номер VLAN — от 1 до 4094");
        end.vid = vid;
        return "";
      }
      if (w[0] === "vlan") return node.ends.map((e) => `порт ${e.peer.node.name}: ${e.trunk ? "trunk (все VLAN)" : `VLAN ${e.vid}`}`).join("\n");
      throw new Bad("bridge: bridge vlan или bridge vlan add dev СОСЕД vid НОМЕР");
    },
    cat(_lab, node, [file]) {
      if (file === "/etc/resolv.conf") return node.dns.map((d) => `nameserver ${d}`).join("\n") || "(пусто)";
      if (file === "/etc/hosts") return ["127.0.0.1 localhost", ...node.hosts.map((h) => `${h.ip} ${h.name}`)].join("\n");
      throw new Bad(`cat: ${file || "укажи файл"}: в учебной сети есть /etc/hosts и /etc/resolv.conf`);
    },
    echo(_lab, node, _w, raw) {
      const m = /^echo\s+["']?(.*?)["']?\s*(>>?)\s*(\S+)$/.exec(raw);
      if (!m) return raw.replace(/^echo\s*/, "").replace(/^["']|["']$/g, "");
      const [a, b] = m[1].trim().split(/\s+/);
      if (m[3] === "/etc/resolv.conf" && a === "nameserver" && isIp(b)) node.dns = m[2] === ">" ? [b] : [...node.dns, b];
      else if (m[3] === "/etc/hosts" && isIp(a) && b) node.hosts = [...(m[2] === ">" ? [] : node.hosts), { ip: a, name: b }];
      else throw new Bad('echo: например, echo "nameserver 10.0.0.53" > /etc/resolv.conf');
      return "";
    },
  };
  Object.assign(COMMANDS, { tracepath: COMMANDS.traceroute, nslookup: COMMANDS.dig, host: COMMANDS.dig });

  /** Выполнить строки ученика. Ошибка в строке останавливает сценарий. */
  function perform(lab, code) {
    const rows = code.split("\n");
    if (rows.length > 300) return "Слишком много команд: до 300 строк.";
    for (const [n, row] of rows.entries()) {
      const line = row.replace(/(^|\s)#.*$/, "").trim();
      if (!line) continue;
      const m = /^([\w-]+)\s*[$>:]\s*(.+)$/.exec(line) || /^([\w-]+)\s+(.+)$/.exec(line);
      const node = m && lab.nodes.get(m[1]);
      const names = [...lab.nodes.keys()].join(", ");
      if (!node) return `Строка ${n + 1}: ${line}\nСначала назови узел: «pc1$ команда». Узлы здесь: ${names}`;
      const raw = m[2].replace(/^sudo\s+/, "").trim();
      const [name, ...w] = raw.split(/\s+/);
      const command = Object.hasOwn(COMMANDS, name) ? COMMANDS[name] : null;
      if (!command) return `Строка ${n + 1}: ${line}\n${name}: command not found. Есть: ${Object.keys(COMMANDS).join(", ")}`;
      if (node.sw && name !== "bridge") return `Строка ${n + 1}: ${line}\nКоммутатор понимает только bridge vlan.`;
      lab.ran.push(`${node.name} ${raw.replace(/\s+/g, " ")}`);
      say(lab, `${node.name}$ ${raw}`);
      try {
        const at = lab.log.length;
        const out = command(lab, node, w, raw);
        const sniffed = lab.log.splice(at);
        if (out) say(lab, out);
        lab.log.push(...sniffed);
      } catch (e) {
        if (!(e instanceof Bad)) throw e;
        return `Строка ${n + 1}: ${line}\n${e.message}`;
      }
    }
    return "";
  }

  // -- схема ----------------------------------------------------------------------------
  const esc = (t) => String(t).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
  const KIND = [[/^sw/, "коммутатор", "#2f9e6e"], [/^(r|gw|isp)\d*/, "маршрутизатор", "#d9822b"], [/^(srv|web|dns|db|dhcp|app|mail|proxy|lb)/, "сервер", "#8b5cf6"], [/./, "компьютер", "#2b7fd9"]];

  function drawing(lab) {
    const nodes = [...lab.nodes.values()];
    const col = new Map();
    for (const start of nodes) {
      if (col.has(start)) continue;
      const shift = Math.min(col.size ? Math.max(...col.values()) + 1 : 0, 6);
      col.set(start, shift);
      for (const queue = [start]; queue.length;) {
        const node = queue.shift();
        for (const e of node.ends) if (!col.has(e.peer.node)) { col.set(e.peer.node, col.get(node) + 1); queue.push(e.peer.node); }
      }
    }
    const columns = [];
    for (const node of nodes) (columns[col.get(node)] ||= []).push(node);
    const cols = columns.filter(Boolean);
    const W = Math.max(640, cols.length * 150), H = Math.round(W * 380 / 640);
    const at = new Map();
    cols.forEach((list, c) => list.forEach((node, r) => at.set(node.name, [(c + 0.5) * W / cols.length, 14 + (r + 0.5) * (H - 60) / list.length])));
    const out = [];
    const line = (a, b, more) => `<line x1="${a[0]}" y1="${a[1]}" x2="${b[0]}" y2="${b[1]}" ${more}/>`;
    for (const [a, b] of lab.wires) {
      const dead = (a.ifc && !a.ifc.up) || (b.ifc && !b.ifc.up);
      out.push(line(at.get(a.node.name), at.get(b.node.name), `stroke="${dead ? "#7a3b46" : "#52708c"}" stroke-width="3"${dead ? ' stroke-dasharray="4 7"' : ""}`));
      const access = [a, b].find((e) => e.node.sw && !e.trunk && e.vid !== 1);
      if (access) {
        const [p, q] = [at.get(a.node.name), at.get(b.node.name)];
        out.push(`<text x="${(p[0] + q[0]) / 2}" y="${(p[1] + q[1]) / 2 - 6}" font-size="12" fill="#ffd36e" text-anchor="middle">VLAN ${access.vid}</text>`);
      }
    }
    const trip = lab.trips.at(-1);
    if (trip) {
      const way = trip.way.filter((name, i) => name !== trip.way[i - 1]).map((name) => at.get(name));
      const color = trip.ok ? "#3dff8a" : "#ff5a6e";
      const d = way.map(([x, y], i) => `${i ? "L" : "M"}${x} ${y}`).join(" ");
      if (way.length > 1) {
        out.push(`<path d="${d}" fill="none" stroke="${color}" stroke-width="5" stroke-linejoin="round" opacity=".85"/>`);
        out.push(`<circle r="9" fill="${color}" stroke="#fff" stroke-width="2"><animateMotion dur="${1 + way.length * 0.5}s" repeatCount="indefinite" path="${d}"/></circle>`);
      }
    }
    for (const node of nodes) {
      const [x, y] = at.get(node.name);
      const [, kind, color] = KIND.find(([rx]) => rx.test(node.name));
      const rows = node.ifs.map((i) => (node.ifs.length > 1 ? `${i.name} ` : "") + (i.up ? (i.ip ? `${i.ip}/${i.prefix}` : "без адреса") : "выключен"));
      const h = 40 + rows.length * 15;
      out.push(`<rect x="${x - 66}" y="${y - h / 2}" width="132" height="${h}" rx="10" fill="#10233a" stroke="${color}" stroke-width="2.5"/>`,
        `<text x="${x}" y="${y - h / 2 + 18}" font-size="15" font-weight="700" fill="#fff" text-anchor="middle">${esc(node.name)}</text>`,
        `<text x="${x}" y="${y - h / 2 + 32}" font-size="10.5" fill="${color}" text-anchor="middle">${kind}</text>`,
        ...rows.map((t, i) => `<text x="${x}" y="${y - h / 2 + 47 + i * 15}" font-size="${node.ifs.length > 1 ? 11 : 12.5}" fill="#cfe6ff" text-anchor="middle">${esc(t)}</text>`));
      if (trip && !trip.ok && trip.at === node.name) out.push(`<path d="M${x + 54} ${y - h / 2 - 8}l20 20m0-20l-20 20" stroke="#ff5a6e" stroke-width="6" stroke-linecap="round"/>`);
    }
    const what = trip ? `${trip.from} → ${trip.dst}${trip.port ? `:${trip.port}` : ""}: ${trip.ok ? "дошёл, ответ вернулся" : `${trip.at ? `${trip.at} — ` : ""}${RU[trip.why] || trip.why}`}` : "Пакеты ещё не отправляли";
    return `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(`Схема сети. ${what}`)}" style="display:block;width:100vw;height:100vh;background:#0a1625;font-family:system-ui,'Segoe UI',sans-serif">`
      + `${out.join("")}<text x="${W / 2}" y="${H - 14}" font-size="15" fill="${trip ? (trip.ok ? "#3dff8a" : "#ff8a98") : "#8fb0c9"}" text-anchor="middle">${esc(what)}</text></svg>`;
  }

  // -- проверка -------------------------------------------------------------------------
  /** Вопросы к сети после команд ученика. Адресата можно назвать именем узла. */
  function questions(lab) {
    const node = (name) => lab.nodes.get(name) || (() => { throw new Error(`нет узла ${name}`); })();
    const ipOf = (name) => (lab.nodes.has(name) ? mine(node(name)) : name);
    const quiet = (fn) => {                          // проверка не должна попасть в вывод и на схему
      const [log, trips] = [lab.log.length, lab.trips.length];
      const caps = [...lab.nodes.values()].filter((n) => n.cap);
      caps.forEach((n) => { n.cap = false; });
      const res = fn();
      caps.forEach((n) => { n.cap = true; });
      lab.log.length = log;
      lab.trips.length = trips;
      return res;
    };
    return {
      node,
      iface: (name, n = 0) => node(name).ifs[n],
      ping: (a, b) => quiet(() => exchange(lab, node(a), ipOf(b), "icmp").status === "open"),
      tcp: (a, b, port) => quiet(() => exchange(lab, node(a), ipOf(b), "tcp", port).status),
      http: (a, url) => quiet(() => fetchUrl(lab, node(a), url).code),
      resolve: (a, name) => quiet(() => resolve(lab, node(a), name)),
      ran: (rx) => lab.ran.some((line) => rx.test(line)),
    };
  }

  function run(job) {
    const res = { output: "", error: "", ok: false, message: "", image: "" };
    const play = (code) => {
      const lab = build(job.page || "pc1: 192.168.1.10/24");
      return { lab, error: perform(lab, code), output: lab.log.join("\n").slice(0, 20000) };
    };
    let mineRun;
    try {
      mineRun = play(job.code);
    } catch (e) {
      return { ...res, error: e instanceof Bad ? `Схема сети: ${e.message}` : `${e.name}: ${e.message}` };
    }
    res.output = mineRun.output;
    res.error = mineRun.error;
    res.svg = drawing(mineRun.lab);
    if (job.mode !== "check" || res.error) return res;
    try {
      if (job.check) {
        const assert = (ok, text) => { if (!ok) throw new Bad(text || "Сеть пока работает не так, как нужно."); };
        new Function("assert", "net", "output", "code", `"use strict";\n${job.check}`)(assert, questions(mineRun.lab), res.output, job.code);
        res.ok = true;
      } else {
        const want = play(job.solution);
        res.ok = !want.error && want.output === res.output;
        if (!res.ok) res.message = `Вывод отличается. Ожидается:\n${want.output.slice(0, 1500)}`;
      }
    } catch (e) {
      res.message = e instanceof Bad ? e.message : `Проверка не удалась: ${e.name}: ${e.message}`;
    }
    return res;
  }

  globalThis.runNetLab = run;
  const other = globalThis.runWebJob;
  globalThis.runWebJob = async (job) => {
    if (job.lang !== "net") return other(job);
    const { svg, ...res } = run(job);
    document.body.style.cssText = "margin:0;overflow:hidden;background:#0a1625";
    document.body.innerHTML = svg || "";
    return res;
  };
})();
