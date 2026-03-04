export type View = 'dashboard' | 'alerts' | 'sources' | 'inbox' | 'profile' | 'login' | 'register';

export interface Alert {
  id: string;
  name: string;
  keyword: string;
  synonyms: string[];
  sources: string[];
  category: string;
  status: 'active' | 'inactive';
}

export interface RSSSource {
  id: string;
  name: string;
  url: string;
  media: string;
  category: string;
}

export interface Notification {
  id: string;
  source: string;
  timestamp: string;
  title: string;
  summary: string;
  category: string;
}

export const IPTC_CATEGORIES = [
  "Arts, Culture and Entertainment",
  "Crime, Law and Justice",
  "Disaster and Accident",
  "Economy, Business and Finance",
  "Education",
  "Environmental Issues",
  "Health",
  "Human Interest",
  "Labour",
  "Lifestyle and Leisure",
  "Politics",
  "Religion and Belief",
  "Science and Technology",
  "Social Issues",
  "Sport",
  "War, Conflict and Fear",
  "Weather"
];
