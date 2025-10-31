package tw.waterballsa.bddworkshop.repository;

import org.springframework.data.repository.CrudRepository;
import org.springframework.stereotype.Repository;
import tw.waterballsa.bddworkshop.entity.Game;

/**
 * GameRepository 用於管理 Game 實體的持久化操作
 */
@Repository
public interface GameRepository extends CrudRepository<Game, String> {
}
