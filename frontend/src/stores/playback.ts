import { defineStore } from 'pinia';
import { ref } from 'vue';

import { addDays, clampDate, nextPlaybackDate } from '@/services/playback';

export type PlaybackSpeed = 1 | 2 | 4;

/** 历史回放状态：驾驶舱、地图页、Inspector、时间轴共用同一个日期和选中地块。 */
export const usePlaybackStore = defineStore('playback', () => {
  const seasonStart = ref('');
  const seasonEnd = ref('');
  const defaultDate = ref('');
  const currentDate = ref('');
  const selectedPlotId = ref<string | undefined>();
  const playing = ref(false);
  const speed = ref<PlaybackSpeed>(1);
  let timer: ReturnType<typeof setTimeout> | undefined;

  function initSeason(season: { start: string; end: string; defaultDate?: string | null }) {
    seasonStart.value = season.start;
    seasonEnd.value = season.end;
    defaultDate.value = season.defaultDate ?? season.end;
    if (!currentDate.value) {
      currentDate.value = defaultDate.value;
    } else {
      currentDate.value = clampDate(currentDate.value, season.start, season.end);
    }
  }

  function setDate(date: string) {
    if (!seasonStart.value) {
      currentDate.value = date;
      return;
    }
    currentDate.value = clampDate(date, seasonStart.value, seasonEnd.value);
  }

  function step(days: number) {
    if (currentDate.value) setDate(addDays(currentDate.value, days));
  }

  function resetToDefault() {
    pause();
    setDate(defaultDate.value);
  }

  function schedule() {
    timer = setTimeout(() => {
      const next = nextPlaybackDate(currentDate.value, seasonEnd.value, 1);
      if (!next) {
        pause();
        return;
      }
      currentDate.value = next;
      schedule();
    }, 1000 / speed.value);
  }

  function play() {
    if (playing.value || !currentDate.value) return;
    if (currentDate.value === seasonEnd.value) setDate(seasonStart.value);
    playing.value = true;
    schedule();
  }

  function pause() {
    playing.value = false;
    if (timer) clearTimeout(timer);
    timer = undefined;
  }

  function toggle() {
    if (playing.value) pause();
    else play();
  }

  function setSpeed(value: PlaybackSpeed) {
    speed.value = value;
    if (playing.value) {
      pause();
      play();
    }
  }

  function selectPlot(plotId: string | undefined) {
    selectedPlotId.value = plotId;
  }

  return {
    seasonStart,
    seasonEnd,
    defaultDate,
    currentDate,
    selectedPlotId,
    playing,
    speed,
    initSeason,
    setDate,
    step,
    resetToDefault,
    play,
    pause,
    toggle,
    setSpeed,
    selectPlot,
  };
});
