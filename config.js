// Everything about the guild that you may want to change by hand.
const SITE={
 discord:'', // paste your permanent Discord invite here, for example https://discord.gg/abc123
 officers:[['Shock','shock6033'],['Isa','issanami'],['Hakim','spinnsters'],['Donq','donq9792']], // name shown, then the Discord username that gets copied
 raid:{days:[4,0],start:20,end:23,zone:'Europe/Paris'}, // 4 = Thursday, 0 = Sunday, in server time
 streams:[{user:'slemeth',name:'Slemeth'},{user:'reallyshock',name:'Shock'}],
 teamRanks:[0,1,2,3,4] // ranks that count as the raid team in the checklist
};
// Guild rank names. 0 is the guild master.
const RANKS={0:'Guild master',1:'Officer',2:'Guild recruiter',3:'Raider',4:'Trial',5:'Alt',6:'Social'};
