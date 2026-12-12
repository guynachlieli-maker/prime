// The landing page runs PRIME's own calculation code, bundled from ../../../src.
export { computeTargets, ACTIVITY_FACTORS } from '../../../../src/engine/targets';
export { simulateJourney, forecastBody, estimateBodyFatFromBmi } from '../../../../src/engine/forecast';
export { planPace, minHealthyWeight, maxLossPct } from '../../../../src/engine/pace';
export { bmi } from '../../../../src/engine/safety';
export { figureWidths, lerpWidths, bodyPaths } from '../../../../src/ui/HoloFigure';
export { SAFETY_CONFIG } from '../../../../src/engine/safety';
export { EMPTY_SCREENING } from '../../../../src/engine/types';
