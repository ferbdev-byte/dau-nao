# -*- coding: utf-8 -*-
"""Agent Orchestrator: gọi lệnh ao, danh sách model và phiên cho AI Lab, quy tắc cho việc giao qua ao.
"""
from thienkhu.may_chu.nen import *  # noqa: F401,F403  (cấu hình, trạng thái chung, emit, logerr và các mô-đun dùng chung)
from thienkhu import may_chu as mc  # noqa: E402  (phần khác của máy chủ gọi theo tên phần: mc.ke_hoach.kh_tick)


# ---------- AI Lab: model va phien trong Agent Orchestrator ----------
def ao_run(args, timeout):
    r = subprocess.run([AO] + args, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                       timeout=timeout, creationflags=NOWIN)
    return r.returncode, r.stdout.decode('utf-8', 'replace'), r.stderr.decode('utf-8', 'replace')


class AoTat(Exception):
    """Ứng dụng điều phối (Agent Orchestrator) không trả lời: daemon chưa chạy, hay lệnh trả mã lỗi, hay không in ra gì."""


def ao_json(args, timeout):
    ma, ra, loi = ao_run(args, timeout)
    if ma != 0 or not ra.strip():
        raise AoTat((loi.strip().splitlines() or ['ao %s trả mã %d, không in ra gì' % (' '.join(args[:2]), ma)])[0][:200])
    return json.loads(ra)


SACT = {'idle': 'đang chờ lệnh', 'working': 'đang làm', 'active': 'đang làm', 'waiting_input': 'đang chờ trả lời',
        'exited': 'đã thoát'}


def du_an_ao(text):
    """Danh sách dự án từ `ao project ls --json`. Dự án của chính trung tâm hiện bằng vai trò, không bằng tên đặt trong ứng dụng."""
    j = json.loads(text)
    ds = (j.get('projects') or j.get('data') or []) if isinstance(j, dict) else j
    ra = [{'id': str(p['id']), 'name': 'Trung tâm điều hành' if str(p['id']) == AO_PROJECT else ' '.join(str(p.get('name') or p['id']).split())[:60]}
          for p in ds if isinstance(p, dict) and re.fullmatch(r'[A-Za-z0-9_\-]{1,40}', str(p.get('id', '')))]
    return sorted(ra, key=lambda p: p['id'] != AO_PROJECT)[:12]


def models_loop():
    cat, t_cat, known, projects = {}, 0, None, []
    while True:
        ok, loi_ao = False, ''
        try:
            if os.path.exists(AO):
                if not cat or time.time() - t_cat > 120:
                    j = ao_json(['agent', 'ls', '--json'], 60)
                    c = {}
                    for a in j.get('supported', []):
                        au = str(a.get('authStatus') or 'unknown').split(' ')[0]
                        if a.get('id') in WALL or au == 'authorized':
                            c[a['id']] = {'id': a['id'], 'label': a.get('label') or a['id'], 'auth': au}
                    if c:
                        cat, t_cat = c, time.time()
                    try:   # cac du an da dang ky trong Agent Orchestrator: giao viec cho model duoc o du an nao trong so nay
                        projects = du_an_ao(ao_run(['project', 'ls', '--json'], 30)[1])
                    except Exception:
                        pass
                data = ao_json(['session', 'ls', '--json', '--all'], 30).get('data', [])
                ok = True
                by, now = {}, {}
                for x in sorted(data, key=lambda x: x.get('updatedAt', ''), reverse=True):
                    if x.get('isTerminated'):
                        continue
                    prs = x.get('prs') or []
                    it = {'id': x.get('id'), 'name': x.get('displayName') or x.get('id'), 'role': x.get('role'), 'project': x.get('projectId'),
                          'status': x.get('status'), 'activity': x.get('activity'), 'pr': prs[0].get('number') if prs else None}
                    by.setdefault(x.get('harness'), []).append(it)
                    now[it['id']] = (x.get('harness'), it['name'], it['activity'], it['pr'])
                if known is not None:
                    for sid, (h, name, actv, pr) in now.items():
                        label = cat.get(h, {}).get('label', h)
                        o = known.get(sid)
                        if o is None:
                            emit('model', 'AI Lab: %s mở phiên “%s”' % (label, name[:60]), model=h)
                        else:
                            if pr and not o[3]:
                                emit('model', '%s mở PR #%s cho “%s”, chờ duyệt' % (label, pr, name[:60]), model=h)
                            elif actv != o[2]:
                                emit('model', '%s · “%s”: %s' % (label, name[:60], SACT.get(actv, actv)), model=h)
                    for sid, o in known.items():
                        if sid not in now:
                            emit('model', '%s kết thúc phiên “%s”' % (cat.get(o[0], {}).get('label', o[0]), o[1][:60]), model=o[0])
                known = now
                order = [i for i in WALL if i in cat] + sorted(i for i in cat if i not in WALL)
                ms = [dict(cat[i], sessions=by.get(i, [])[:6]) for i in order]
                with lock:
                    snap['models'] = ms
        except AoTat as e:
            loi_ao = str(e)        # ứng dụng điều phối đang tắt: mục Cần để ý đã báo, không ghi traceback mỗi 6 giây
        except Exception:
            logerr()
        with lock:
            snap['ao'] = {'installed': os.path.exists(AO), 'ok': ok, 'project': AO_PROJECT, 'projects': projects, 'loi': '' if ok else loi_ao}
            if not ok:
                for m in snap['models']:
                    m['sessions'] = []
        time.sleep(6 if ok or not os.path.exists(AO) else 60)


TASK_RULES = ('Việc do người điều hành giao từ trang điều hành của ' + TEN_CONG_TY + '. Làm theo CLAUDE.md của dự án, viết và trả lời bằng tiếng Việt. '
              'Làm trên nhánh riêng, xong thì mở PR và dừng lại, không tự gộp. Việc cần làm: ')
