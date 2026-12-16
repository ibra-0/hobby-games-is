import type { Product } from '../types'
// name, category, price ₸, min, max, age, minutes, stock (made-up demo data)
const rows: [string,string,number,number,number,number,number,number][] = [
['Catan','Strategy',18990,3,4,10,90,8],['Carcassonne','Family',12990,2,5,7,40,12],['Ticket to Ride','Family',22990,2,5,8,60,6],
['Azul','Abstract',15990,2,4,8,40,9],['Codenames','Party',8990,4,8,14,20,15],['Dixit','Party',14990,3,8,8,30,7],
['Pandemic','Cooperative',19990,2,4,8,45,3],['Splendor','Strategy',16990,2,4,10,30,10],['7 Wonders','Strategy',23990,3,7,10,30,5],
['Uno','Card',2990,2,10,7,15,30],['Dobble','Party',5990,2,8,6,15,20],['Munchkin','Card',9990,3,6,10,60,11],
['Exploding Kittens','Card',8490,2,5,7,15,14],['Terraforming Mars','Strategy',29990,1,5,12,120,2],['Wingspan','Strategy',27990,1,5,10,70,4],
['Kingdomino','Family',9490,2,4,8,20,13],['Love Letter','Card',4990,2,6,10,20,18],['The Crew','Cooperative',6990,2,5,10,20,9],
['Jenga','Family',7990,1,8,6,20,16],['Mysterium','Cooperative',21990,2,7,10,45,3]]
export const products: Product[] = rows.map(([name,category,price,min_players,max_players,min_age,play_time_minutes,stock_quantity],i)=>
  ({id:`00000000-0000-4000-8000-${String(i+1).padStart(12,'0')}`,name,category,price,min_players,max_players,min_age,play_time_minutes,stock_quantity,
  difficulty: play_time_minutes>60?'hard':play_time_minutes>25?'medium':'easy', mechanics:[category], description:`${category} board game.`, image_url:''}))
