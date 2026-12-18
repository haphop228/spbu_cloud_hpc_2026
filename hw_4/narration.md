# A video streaming service

## 1. What happens when viewers press play?

Imagine a hundred thousand people starting the same film in a single minute. What should the application servers do, and where should the video come from? This is a proposed design for a subscription service like Netflix. All the figures in this example are assumptions or calculations.

## 2. Who owns each decision?

A viewer signs in and selects a profile. Authentication checks identity. The User service owns profiles and remembers where playback stopped. The Catalog lists available titles. Recommendations can personalize that list, but a timeout simply brings up popular films. Billing owns subscription status. The Streaming service uses that status to decide whether the viewer can watch a particular title.

## 3. Playback takes two paths

When the viewer presses play, the gateway sends a request to the Streaming service. It checks the profile, subscription and regional rights. If all checks pass, the player receives a playlist address and a signed cookie valid for fifteen minutes. The player then requests four second segments directly from the content delivery network. The network checks access even on a cache hit. Only a miss requires a trip to the private origin.

## 4. How much traffic reaches the servers?

Assume one million sessions a day, each lasting one hour. Each session makes twelve requests before playback, one start request, four renewals and a hundred and twenty progress updates. That adds up to a hundred and thirty seven million application requests a day. At four times the average rate, the gateway handles about six thousand three hundred requests per second. The delivery network handles nearly forty two thousand segment requests per second.

## 5. Cache misses set the load on the origin

At four megabits per second per viewer, peak delivery reaches about six hundred and sixty seven gigabits per second. If the cache serves ninety seven percent of the bytes, the origin supplies twenty gigabits per second. A drop to ninety percent pushes that figure above sixty six. Before a premiere, I would preload the opening segments and measure the share of bytes served from cache in each region.

## 6. When is a film ready?

Publishing a film takes longer than an ordinary web request. A worker reads the source file and creates several versions at different bit rates. It verifies the playlists and segments before marking the film ready. The worker saves that change and an event in one database transaction. A relay sends the event to the broker. The Catalog ignores duplicates and publishes each version only once.

## 7. Storage depends on the number of versions

A viewer watches one version at a time, but the platform stores every version. Assume ten thousand films at two hours each. If their combined bit rate per title is twelve megabits per second, we need a hundred and eight terabytes for one copy. Two copies take two hundred and sixteen terabytes. The original masters and the delivery caches need a separate budget.

## 8. The premiere test

The average day can hide a burst. A hundred thousand starts in one minute means nearly seventeen hundred starts per second. I would test two thousand starts per second for a minute, with recommendations offline. The target is a first frame within two seconds for at least ninety five percent of eligible attempts. I would also test expired subscriptions separately. A failure to confirm access must never grant a new session.
