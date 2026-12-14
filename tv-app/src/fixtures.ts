declare const process: { env: { EXPO_PUBLIC_EMPTY_LINEUP?: string } };

export type Programme = {
  id: string;
  title: string;
  artwork: number;
  video: number;
};

export const lineup: readonly Programme[] = process.env.EXPO_PUBLIC_EMPTY_LINEUP === '1' ? [] : [
  {
    id: 'bay',
    title: 'Sunset Sail',
    artwork: require('../assets/generated/bay.jpg'),
    video: require('../assets/generated/bay.mp4'),
  },
  {
    id: 'night',
    title: 'Moonlight Express',
    artwork: require('../assets/generated/night.jpg'),
    video: require('../assets/generated/night.mp4'),
  },
];
