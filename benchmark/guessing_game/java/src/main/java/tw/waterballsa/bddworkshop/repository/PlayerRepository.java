package tw.waterballsa.bddworkshop.repository;

import org.springframework.data.repository.CrudRepository;
import org.springframework.stereotype.Repository;
import tw.waterballsa.bddworkshop.entity.Player;

/**
 * PlayerRepository 用於管理 Player 實體的持久化操作
 */
@Repository
public interface PlayerRepository extends CrudRepository<Player, Long> {
}
