"""Read-side helpers from Jarvis, December 2026.

These functions operate on structured, trusted records. The caller validates
source quotes and writer identities before recording events. A writer stamp
here checks event metadata for consistency. It cannot authenticate a writer.
The public subset omits the writer, ledger, model and tool dispatch.
"""


def changes_rule(item, change):
    """[MEMTRACE-1220] 确认随正文、适用对象和时间条件走。仅调整权重不算改口。"""
    return (item.get('kind') == 'rule' and item.get('sir_confirmation') == 'confirmed'
            and 'sir_confirmation' not in change
            and any(key in change and (change[key] or None) != (item.get(key) or None)
                    for key in ('text', 'about', 'when')))


def written_turn(row):
    """[MEMTRACE-1220] 写入轮与所引原话的轮号互不替代。主脑继承步须有独立同号时钟。"""
    sid = row.get('step_id')
    if not isinstance(sid, str) or not sid.strip() or row.get('step_mouth') != 'main':
        return ''
    clocks = [row.get(k) for k in ('tick_id', 'turn_id', 'beat_id') if row.get(k)]
    if any(c != sid for c in clocks):
        return ''
    if row.get('step_source') == 'explicit' or (row.get('step_source') == 'inherited' and clocks):
        return sid
    return ''


def native_stamp(row):
    """VOLITION-1222. Validate a native writer's recorded time, step, mouth and clocks."""
    if not isinstance(row, dict):
        return False
    ts = row.get('ts')
    if type(ts) not in (int, float) or not 0 < ts < float('inf'):
        return False
    if row.get('writer') == 'main_brain':
        return bool(written_turn(row))
    # The thinking step is a beat. Its native tool session has a separate clock.
    beat, tick = row.get('step_id'), row.get('tick_id')
    return bool(row.get('writer') == 'inner_thought' and row.get('step_mouth') == 'itd'
                and row.get('step_source') in ('explicit', 'inherited')
                and isinstance(beat, str) and beat.strip() and isinstance(tick, str) and tick.strip()
                and row.get('beat_id', beat) == beat and row.get('turn_id', tick) == tick)


def own_view_signed(row):
    """Only a signed native stance add or revision can speak for me."""
    return native_stamp(row) and (row.get('ev') == 'revise'
                                  or (row.get('ev') == 'add' and row.get('kind') == 'stance'))


def changes_claim(item, change):
    return any(k in change and (change[k] or None) != (item.get(k) or None)
               for k in ('text', 'about', 'when', 'why', 'refs'))


def fold_own_view(item, row, change, *, enabled=True):
    """A changed claim loses its old signature. Notes, priorities and unchanged fields do not."""
    if item.get('kind') != 'stance' or item.get('state') != 'held':
        return
    value = change.get('own_view')
    if isinstance(value, bool) and own_view_signed(row):
        if enabled:
            item['own_view'] = value
        # Source warnings travel with the current refs even when the ownership gate is off.
        if value and row['ev'] == 'revise' and ('refs' in change or changes_claim(item, change)):
            refs = change.get('refs', list(event_refs(row)))
            if 'refs' not in change:
                item['refs'] = refs
            for flag in ('unsourced', 'quote_unverified', 'self_sourced'):
                if row.get(flag):
                    item[flag] = row[flag]
                else:
                    item.pop(flag, None)
            if not refs:
                item['unsourced'] = True
    elif changes_claim(item, change):
        item.pop('own_view', None)


def current_events(item):
    """[NETLENS-1220] 仅用于主动关联。按账内顺序倒读到最近的引用替换，含替换事件自己的出处。"""
    if item.get('state', 'held') != 'held' or item.get('sir_confirmation') == 'rejected':
        return
    for ev in reversed(item.get('events') or item.get('notes') or ()):
        if not isinstance(ev, dict) or ev.get('ev') == 'add':
            continue
        yield ev
        if ev.get('ev') == 'revise' and 'refs' in (ev.get('set') or {}):
            break


def event_refs(row):
    refs = row.get('refs')
    if isinstance(refs, str):
        return (refs,)
    return refs if isinstance(refs, (list, tuple)) else ()


def current_refs(item):
    """[MEMTRACE-1220] 正文取现状，另取最近一次替换引用以来的修订和附记出处。"""
    if item.get('state', 'held') != 'held' or item.get('sir_confirmation') == 'rejected':
        return
    yield from event_refs(item)
    for ev in current_events(item):
        yield from event_refs(ev)


def confirmation(item):
    """从最后一笔确认事件取出处。历史确认无绑定时不声称已核过原话。"""
    status = item.get('sir_confirmation')
    if status != 'confirmed':
        return ('已否决' if status == 'rejected' else '待确认'), ()
    for ev in reversed(item.get('events') or [item]):
        if not isinstance(ev, dict):
            continue
        fields = ev.get('set') if ev.get('ev') == 'revise' else ev
        if not isinstance(fields, dict) or fields.get('sir_confirmation') != 'confirmed':
            continue
        refs = tuple(r for r in ev.get('refs') or () if isinstance(r, str)
                     and r.startswith(('turn:', 'sir_quote:')) and r.partition(':')[2].strip())
        if (not ev.get('quote_unverified') and any(r.startswith('turn:') for r in refs)
                and any(r.startswith('sir_quote:') for r in refs)):
            return '已确认', refs
        break
    return '确认出处未核', ()
