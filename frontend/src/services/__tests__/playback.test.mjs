import assert from 'node:assert/strict';

const playback = await import('../playback.ts');

const START = '2025-05-20';
const END = '2025-09-30';

// 日期运算跨月、夹在季节内
assert.equal(playback.addDays('2025-05-31', 1), '2025-06-01');
assert.equal(playback.daysBetween(START, END), 133);
assert.equal(playback.clampDate('2025-05-01', START, END), START);
assert.equal(playback.clampDate('2025-10-05', START, END), END);
assert.deepEqual(playback.windowAround('2025-05-22', 7, 7, START, END), { startDate: START, endDate: '2025-05-29' });

// 位置：第一天 0%，134 天中每天约 0.746%
assert.equal(playback.datePercent(START, START, END), 0);
assert.ok(Math.abs(playback.datePercent(END, START, END) + playback.dayWidthPercent(START, END) - 100) < 1e-9);

// 播放到季末停止
assert.equal(playback.nextPlaybackDate('2025-07-22', END), '2025-07-23');
assert.equal(playback.nextPlaybackDate(END, END), null);
assert.equal(playback.nextPlaybackDate('2025-09-29', END, 4), END);

// 生育期色带：晚插地块前面补"插秧前"，色带首尾相接覆盖整季
const stages = [
  { stage_code: 'recovering', stage_name: '返青期', start_date: '2025-05-25', end_date: '2025-06-04' },
  { stage_code: 'tillering', stage_name: '分蘖期', start_date: '2025-06-05', end_date: null },
];
const segments = playback.stageSegments(stages, START, END);
assert.deepEqual(segments.map((s) => s.stageCode), ['pre_transplant', 'recovering', 'tillering']);
assert.equal(segments[0].left, 0);
assert.ok(Math.abs(segments[0].left + segments[0].width - segments[1].left) < 1e-9);
assert.ok(Math.abs(segments[2].left + segments[2].width - 100) < 1e-9);
assert.equal(segments[1].color, playback.STAGE_COLORS.recovering);

// 同日事件合并、季外事件丢弃
const groups = playback.groupEventsByDay([
  { event_type: 'transplant', event_name: '插秧', started_at: '2025-05-20T08:00:00+08:00' },
  { event_type: 'fertilization', event_name: '追肥', started_at: '2025-05-20T07:00:00+08:00' },
  { event_type: 'field_inspection', event_name: '巡查', started_at: '2025-07-25T09:00:00+08:00' },
  { event_type: 'x', event_name: '季外', started_at: '2025-10-02T09:00:00+08:00' },
], START, END);
assert.deepEqual(groups.map((g) => [g.date, g.events.length]), [['2025-05-20', 2], ['2025-07-25', 1]]);

// 当前阶段
assert.equal(playback.stageOn(stages, '2025-06-10').stage_code, 'tillering');
assert.equal(playback.stageOn(stages, '2025-05-21'), undefined);

console.log('playback service tests passed');
