export function isChatVisible(entry: Pick<IntersectionObserverEntry, 'isIntersecting' | 'intersectionRatio' | 'rootBounds' | 'boundingClientRect'>) {
  // 헤더와 문의 버튼을 뺀 영역에 채팅창 절반이 들어오지 않는 짧은 화면도 재생함
  const shortView = entry.rootBounds && entry.rootBounds.height < entry.boundingClientRect.height / 2
  return entry.isIntersecting && entry.intersectionRatio >= (shortView ? .25 : .5)
}
