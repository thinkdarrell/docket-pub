"""The words and the dollar amounts that many of Birmingham's agenda items share. Written by
docs/research/2027-01-01-vote-links-finish/count_item_words.py;
not edited by hand.

Of 23,112 items of development meetings, `COMMON_WORDS` stand in 150 or more each, small letters, without a plural's `s`;
`COMMON_AMOUNTS` in 20 or more. `docket.analysis.vote_item_match` reads an item's own names and its own amounts as
those that are not here.
"""

COMMON_WORDS = frozenset("""
a abatement accept accepting acces accomplish accordance account acre act action activitie add addition
additional administrative adopt adopted adoption advanced against agent agreement airport aka al alabama alg
all alley allocated allocation allow allowed along also amend amended amending amendment american amount an
and annual any application appointing appointment appropriate appropriated appropriating appropriation
approval approving april are area arrington art as assenting assessed assessing assessment assist assistance
assistant association at atlanta attend attorney august authority authorize authorized authorizing automobile
availability ave avenue avondale award awarded b based batch be been beer beg begin behalf being benefit
bessemer best between bham bid birmingham bl black blk block blue blvd board body bond boulevard boundarie
boyle brown budget building bush busines by c cairo can capital car carver case center central certain
certificate certified change chapter charle chevrolet chief church cir circle citizen city claim clas
cleveland co code collection college color columbia com come commence commercial committee community company
compensation compton condemned conference consider constitute construction consulting cont contained
contingent contract control convenience cooperative copeland cor corporation cos cost cotton council councilor
county court creek ct current d dangerou day dba december declared declaring deed deliver demolished
demolition department departmental desc design determining dev development directing director discretionary
district division document doing dolomite donald door dr drive druid due during e each east eborn economic
education edward ely elyton emergency employee end ending engineering ensley enter enterprise environmental
equipment error est estate estimated et eureka event ex exc exceed except execute existing expend expenditure
expense expiring f facilitie facility fairmont fairview family february fee feet field file filed finance
financial finding fire first fiscal five fixing fol following food for ford form foundation four from ft
fulton fund funding furniture further fy g garden gate general george georgia gl goldwire good goodwill grant
granting grasselli gray graymont green group grove growing h hall harriman have haven having health hear
hearing height held henry her hghld hgld hgt high highland highway hill hillman hine home hooper house housing
howard hts hudson huey huffman hundred hwy i id ii imp improvement in inc incentive include including
inclusive incurred industrial information inglenook inoperable install installation insurance int inter
interest interested into investment is ishkooda issuance issue it item itemized its j jackson jame january
jefferson john johnson jone jr july june k kimberly king kingston l lake land last law ld league lee legal les
letter library license lien light lincoln line liquor llc ln located location lot lounge lowest lump ly lying
m mail maintain maintenance make management manor map maple march martin mason master matter may mayor medical
meeting member miller miscellaneou montgomery month morri most motor mountain municipal n naber national ne
necessary necessity needed neighborhood nely new next nly no non north norwood not notice november noxiou
nuisance number nw nwly o oak oakwood objection october of off office officer official on one operate
operation oporto or order ordinance original other over owen owenton owner p paid parcel park parker parking
parkway part partie pay payable payment pb pearson penfield per period permit person pg phase phillip pike
pine pl place plan planning plat pleasant pob point police posted powderly pratt premise presented price
princeton professional program project promote propertie property proposal proposed protest provide providing
provision pt public purchase purchasing purpose pursuant q r range rd real realty received recommendation
recreation red redevelopment reed refund registered reimbursable related relative remittance removal remove
renewal rental repair replacement representing requesting required rescue resident resolution resource
responsible responsive restaurant resub resur resurvey retail revenue richard ridge right rising rlty road
roebuck roosevelt row rr rw s safety said sale school scott sd se sec second sect section sector security sely
sent september serve service session setting settlement seven shall shuttlesworth side sign silver single site
situated six sly smith smithfield so software solution source south southern spaulding special specification
spring square st state station steiner store street strip structure sub subdiv subject submitted substantial
substantially such suite sum supplie supply support sur survey sw swly system t tag tarrant tax taxe ten tenn
ter term terrace th that the their thence thereafter thereon these thi thoma three through throughout thru
title to todd total town township tp tract traffic training transfer transferring transportation trash truck
tuscaloosa two twsp u under unit united unknown unsafe up upon urban use used v vacation valley vann variou
vehicle view village vin w walker ware warrior was washington water way weed wenonah west whereby which white
will william wine with within wly wood woodland woodlawn work wreck wylam y year youth z zone zoning
""".split())

COMMON_AMOUNTS = frozenset("""
1.00 100.00 1000.00 10000.00 100000.00 1000000.00 12000.00 125000.00 1500.00 15000.00 150000.00 1500000.00
200.00 2000.00 20000.00 200000.00 2000000.00 250.00 2500.00 25000.00 250000.00 300.00 3000.00 30000.00
300000.00 3500.00 35000.00 400.00 4000.00 40000.00 400000.00 45000.00 500.00 5000.00 50000.00 500000.00 600.00
6000.00 60000.00 63389.02 7500.00 75000.00
""".split())
